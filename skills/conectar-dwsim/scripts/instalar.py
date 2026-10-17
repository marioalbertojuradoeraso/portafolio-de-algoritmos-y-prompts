"""Instalador Windows x64 de DWSIM MCP. Solo biblioteca estandar de Python 3.11+."""
import argparse
import datetime as dt
import json
import math
import os
from pathlib import Path
import platform
import queue
import shutil
import subprocess
import sys
import threading
import time

VERSION = 'v10.2.11'
COMMIT = '770c46680c72e3966fc1ff2e31698d341ffba670'
REPO = 'https://github.com/DanWBR/dwsim10.git'


def run(args, **kwargs):
    print('+ ' + subprocess.list2cmdline([str(a) for a in args]), flush=True)
    return subprocess.run([str(a) for a in args], check=True, **kwargs)


def backup(path):
    if path.exists():
        target = path.with_name(path.name + '.bak-' + dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        shutil.copy2(path, target)
        return target


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    backup(path)
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)


def downloads():
    # Known Folder: respeta Descargas redirigidas, OneDrive y rutas con espacios.
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders') as key:
        try:
            value, _ = winreg.QueryValueEx(key, '{374DE290-123F-4565-9164-39C4925E467B}')
            return Path(os.path.expandvars(value))
        except FileNotFoundError:
            return Path.home() / 'Downloads'


def require_tools():
    missing = []
    for command, package in [('git', 'Git.Git'), ('dotnet', 'Microsoft.DotNet.SDK.10')]:
        ready = shutil.which(command)
        if command == 'dotnet' and ready:
            ready = any(line.startswith('10.') for line in subprocess.check_output([ready, '--list-sdks'], text=True).splitlines())
        if not ready:
            if not shutil.which('winget'):
                raise RuntimeError('Falta winget. Instalar App Installer de Microsoft y volver a ejecutar.')
            run(['winget', 'install', '--id', package, '--exact', '--source', 'winget'])
            missing.append(command)
    if missing:
        # El proceso actual no recibe el PATH actualizado por los instaladores.
        for folder in [Path(os.environ['ProgramFiles']) / 'Git' / 'cmd', Path(os.environ['ProgramFiles']) / 'dotnet', Path(os.environ['LOCALAPPDATA']) / 'Programs' / 'Git' / 'cmd']:
            os.environ['PATH'] = str(folder) + os.pathsep + os.environ['PATH']
    for command in ['git', 'dotnet']:
        if not shutil.which(command):
            raise RuntimeError('Cerrar la terminal y repetir el instalador: falta ' + command)
    sdks = subprocess.check_output(['dotnet', '--list-sdks'], text=True)
    if not any(line.startswith('10.') for line in sdks.splitlines()):
        raise RuntimeError('No se encontro el SDK .NET 10. Reiniciar la terminal y repetir.')


class MCP:
    def __init__(self, command, log, timeout=180):
        self.log = open(log, 'w', encoding='utf-8')
        self.p = subprocess.Popen(command, cwd=str(Path(command[0]).parent), stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=self.log, text=True, encoding='utf-8', bufsize=1)
        self.responses = queue.Queue()
        self.number = 0
        self.timeout = timeout
        def read():
            for line in self.p.stdout:
                self.responses.put(line)
            self.responses.put(None)
        self.reader = threading.Thread(target=read, daemon=True)
        self.reader.start()

    def send(self, obj):
        self.p.stdin.write(json.dumps(obj, ensure_ascii=False) + '\n')
        self.p.stdin.flush()

    def request(self, method, params=None):
        self.number += 1
        number = self.number
        self.send({'jsonrpc': '2.0', 'id': number, 'method': method, 'params': params or {}})
        deadline = time.monotonic() + self.timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RuntimeError('Tiempo agotado en ' + method + '. Revisar el registro MCP.')
            try:
                line = self.responses.get(timeout=remaining)
            except queue.Empty:
                raise RuntimeError('Tiempo agotado en ' + method + '. Revisar el registro MCP.') from None
            if line is None:
                raise RuntimeError('El servidor MCP se cerro antes de responder.')
            obj = json.loads(line)
            if obj.get('id') != number:
                continue
            if 'error' in obj:
                raise RuntimeError(json.dumps(obj['error'], ensure_ascii=False))
            return obj['result']

    def tool(self, name, arguments):
        result = self.request('tools/call', {'name': name, 'arguments': arguments})
        if result.get('isError'):
            raise RuntimeError(json.dumps(result, ensure_ascii=False))
        texts = [v['text'] for v in result.get('content', []) if v.get('type') == 'text']
        if not texts:
            raise RuntimeError('Respuesta sin contenido: ' + name)
        value = json.loads(texts[0])
        if 'error' in value:
            raise RuntimeError(str(value['error']))
        return value

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            self.p.kill()
            self.p.wait()
        finally:
            self.p.stdout.close()
            self.reader.join(timeout=1)
            self.log.close()


def validate_results(result):
    def near(key, expected, tolerance):
        value = result.get(key)
        if not isinstance(value, (float, int)) or not math.isfinite(value) or abs(value - expected) > tolerance:
            raise RuntimeError('Resultado inesperado para ' + key + ': ' + str(value))
    near('temperature_K', 298.15, .01)
    near('pressure_Pa', 101325, 1)
    near('mass_flow_kg_s', 1, 1e-6)
    phases = result.get('phases', [])
    liquid = [p for p in phases if 'liquid' in p.get('name', '').lower() and p.get('fraction', 0) > .999]
    vapor = [p for p in phases if 'vapor' in p.get('name', '').lower()]
    if not liquid or not vapor:
        raise RuntimeError('No se identificaron las fases liquida y vapor en la respuesta.')
    density = liquid[0].get('density_kg_m3', 0)
    fraction = vapor[0].get('fraction', -1)
    if not (math.isfinite(density) and 995 <= density <= 999 and math.isfinite(fraction) and abs(fraction) < 1e-6):
        raise RuntimeError('Densidad o fraccion de vapor fuera del intervalo esperado.')
    return {'density_kg_m3': density, 'vapor_fraction': fraction}


def smoke(command, workspace):
    previous = workspace / 'verificacion-dwsim.json'
    if previous.exists():
        backup(previous)
        previous.unlink()
    client = MCP(command, workspace / 'dwsim-mcp.log')
    try:
        client.request('initialize', {'protocolVersion': '2024-11-05', 'capabilities': {}, 'clientInfo': {'name': 'conectar-dwsim-test', 'version': '1.0'}})
        client.send({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
        tools = client.request('tools/list')['tools']
        required = ['dwsim_flowsheet_create', 'dwsim_thermo_add_compounds', 'dwsim_thermo_list_property_packages', 'dwsim_thermo_set_property_package', 'dwsim_stream_add_material', 'dwsim_solve_run', 'dwsim_stream_get_results', 'dwsim_flowsheet_save', 'dwsim_flowsheet_close', 'dwsim_flowsheet_load', 'dwsim_flowsheet_list_objects']
        available = {t['name'] for t in tools}
        if set(required) - available:
            raise RuntimeError('Faltan herramientas MCP: ' + str(set(required) - available))
        fs = client.tool('dwsim_flowsheet_create', {'name': 'Primera simulacion'})['flowsheet_id']
        args = {'flowsheet_id': fs}
        client.tool('dwsim_thermo_add_compounds', dict(args, names=['Water']))
        packages = client.tool('dwsim_thermo_list_property_packages', args)['property_packages']
        if 'Steam Tables (IAPWS-IF97)' not in packages:
            raise RuntimeError('Steam Tables (IAPWS-IF97) no esta disponible.')
        client.tool('dwsim_thermo_set_property_package', dict(args, name='Steam Tables (IAPWS-IF97)'))
        client.tool('dwsim_stream_add_material', dict(args, name='Agua', temperature_K=298.15, pressure_Pa=101325, mass_flow_kg_s=1, composition={'Water': 1}))
        solved = client.tool('dwsim_solve_run', dict(args, timeout_s=120))
        if solved.get('ok') is not True or solved.get('error_count') != 0:
            raise RuntimeError('Fallo del solver: ' + json.dumps(solved, ensure_ascii=False))
        objects = solved.get('objects', [])
        if not any(o.get('name') == 'Agua' and o.get('calculated') is True for o in objects):
            raise RuntimeError('La corriente Agua no esta calculada.')
        # Conservar todos los hallazgos. Solo STREAM_DANGLING es esperado en este ejemplo aislado.
        unexpected = [f for f in solved.get('findings', []) if f.get('code') != 'STREAM_DANGLING']
        if unexpected:
            raise RuntimeError('Hallazgos que requieren revision: ' + json.dumps(unexpected, ensure_ascii=False))
        results = client.tool('dwsim_stream_get_results', dict(args, name='Agua'))
        checked = validate_results(results)
        output = workspace / 'Primera_simulacion.dwxmz'
        if output.exists():
            output = workspace / ('Primera_simulacion_' + dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.dwxmz')
        saved = client.tool('dwsim_flowsheet_save', dict(args, filepath=str(output), compressed=True))
        if not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError('El servidor no creo el archivo de simulacion.')
        client.tool('dwsim_flowsheet_close', args)
        loaded = client.tool('dwsim_flowsheet_load', {'filepath': str(output)})['flowsheet_id']
        listed = client.tool('dwsim_flowsheet_list_objects', {'flowsheet_id': loaded})
        if not any(o.get('name') == 'Agua' for o in listed['objects']):
            raise RuntimeError('El archivo reabierto no contiene Agua.')
        client.tool('dwsim_flowsheet_close', {'flowsheet_id': loaded})
        report = {'status': 'passed', 'version': VERSION, 'commit': COMMIT, 'tool_count': len(tools), 'results': checked, 'raw_results': results, 'solver': solved, 'saved': saved, 'reopened': True}
        write_json(workspace / 'verificacion-dwsim.json', report)
        return report
    finally:
        client.close()


def build(root):
    require_tools()
    source = root / 'source'
    binary = root / 'server' / 'dwsim-mcp.exe'
    marker = root / 'build.json'
    if binary.is_file() and marker.is_file() and json.loads(marker.read_text()).get('commit') == COMMIT:
        return binary
    if not source.exists():
        run(['git', 'clone', '--depth', '1', '--branch', VERSION, REPO, source])
    head = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    if head != COMMIT:
        raise RuntimeError('El codigo existente no coincide con la version fijada. Usar otra --root; no se borraron archivos.')
    changed = subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain'], text=True)
    if changed.strip():
        raise RuntimeError('El codigo fuente tiene cambios locales. No se modificara; usar otra --root.')
    run(['git', '-C', source, 'submodule', 'update', '--init', '--recursive'])
    root.mkdir(parents=True, exist_ok=True)
    with open(root / 'compilacion.log', 'w', encoding='utf-8') as log:
        print('Compilando DWSIM. Puede tardar varios minutos. Registro: ' + log.name, flush=True)
        run(['dotnet', 'publish', source / 'tools/DWSIM.MCPServer/DWSIM.MCPServer.csproj', '-c', 'Release', '-r', 'win-x64', '--self-contained', 'true', '-o', binary.parent], stdout=log, stderr=subprocess.STDOUT)
    if not binary.is_file():
        raise RuntimeError('La compilacion no produjo dwsim-mcp.exe.')
    write_json(marker, {'version': VERSION, 'commit': COMMIT})
    return binary


def configure(agent, binary, workspace):
    if agent == 'opencode':
        if not shutil.which('opencode'):
            raise RuntimeError('OpenCode no esta instalado o no esta en PATH.')
        path = workspace / 'opencode.json'
        if (workspace / 'opencode.jsonc').exists():
            raise RuntimeError('Existe opencode.jsonc. No se modifico: integrar la configuracion MCP con el agente preservando JSONC.')
        data = json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {'$schema': 'https://opencode.ai/config.json'}
        expected = {'type': 'local', 'command': [str(binary), '--stdio'], 'enabled': True, 'timeout': 180000}
        existing = data.setdefault('mcp', {}).get('dwsim')
        if existing and existing != expected:
            raise RuntimeError('Ya existe otro MCP dwsim en OpenCode. No se sobrescribio.')
        data['mcp']['dwsim'] = expected
        write_json(path, data)
        return
    cli = shutil.which(agent)
    if not cli:
        raise RuntimeError(agent + ' no esta instalado o no esta en PATH.')
    get_args = [cli, 'mcp', 'get', 'dwsim'] + (['--json'] if agent == 'codex' else [])
    existing = subprocess.run(get_args, capture_output=True, text=True)
    if existing.returncode == 0:
        # La salida CLI puede escapar las barras de Windows en JSON.
        normalized = existing.stdout.replace('\\\\', '\\').lower()
        if str(binary).lower() not in normalized:
            raise RuntimeError('Ya existe un MCP dwsim diferente en ' + agent + '. Se conservo. Revisarlo antes de reemplazarlo.')
        print('Reutilizando MCP dwsim ya registrado en ' + agent)
    elif agent == 'claude':
        backup(Path.home() / '.claude.json')
        run([cli, 'mcp', 'add', '--transport', 'stdio', '--scope', 'user', 'dwsim', '--', binary, '--stdio'])
    else:
        backup(Path(os.environ.get('CODEX_HOME', str(Path.home() / '.codex'))) / 'config.toml')
        run([cli, 'mcp', 'add', 'dwsim', '--', binary, '--stdio'])
    # Verifica que la configuracion se puede leer; el test de calculo directo ya se ejecuto.
    run(get_args)


def install_skill(agent, workspace):
    source = Path(__file__).resolve().parent.parent
    parent = {'claude': '.claude', 'codex': '.agents', 'opencode': '.opencode'}[agent]
    target = workspace / parent / 'skills' / 'conectar-dwsim'
    if target.exists():
        if (target / 'SKILL.md').read_bytes() != (source / 'SKILL.md').read_bytes():
            raise RuntimeError('Existe una skill diferente en ' + str(target) + '. No se sobrescribio.')
        return
    shutil.copytree(source, target, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.git'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--agent', choices=['claude', 'codex', 'opencode', 'auto'], default='auto')
    parser.add_argument('--root', type=Path)
    parser.add_argument('--workspace', type=Path)
    parser.add_argument('--server', type=Path, help='Reutilizar un servidor existente, sin compilar')
    args = parser.parse_args()
    if sys.platform != 'win32' or platform.machine().lower() not in ('amd64', 'x86_64'):
        parser.error('Esta edicion admite Windows x64; no ARM, WSL, Linux ni macOS.')
    root = (args.root or Path(os.environ['LOCALAPPDATA']) / 'DWSIM-MCP-Aula').resolve()
    workspace = (args.workspace or downloads() / 'Simulaciones_DWSIM').resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    root.mkdir(parents=True, exist_ok=True)
    log = workspace / 'instalacion-dwsim.log'
    previous = workspace / 'instalacion-dwsim.json'
    if previous.exists():
        backup(previous)
        previous.unlink()
    agents = [a for a in ['claude', 'codex', 'opencode'] if shutil.which(a)] if args.agent == 'auto' else [args.agent]
    if not agents:
        raise RuntimeError('No se encontro Claude Code, Codex ni OpenCode. Instalar e iniciar sesion en un agente y repetir.')
    try:
        binary = args.server.resolve() if args.server else build(root)
        if not binary.is_file():
            raise RuntimeError('No existe el ejecutable indicado: ' + str(binary))
        report = smoke([str(binary), '--stdio'], workspace)
        for agent in agents:
            configure(agent, binary, workspace)
            install_skill(agent, workspace)
        write_json(workspace / 'instalacion-dwsim.json', {'status': 'passed', 'agents': agents, 'binary': str(binary), 'workspace': str(workspace), 'verification': report['results']})
        log.write_text('Instalacion y prueba completadas.\n', encoding='utf-8')
        print('LISTO. Ejemplo guardado y reabierto; densidad:', report['results']['density_kg_m3'])
        print('Carpeta:', workspace)
        print('Abrir una NUEVA sesion del agente desde esa carpeta. No necesita iniciar el servidor manualmente.')
    except Exception as error:
        log.write_text(str(error) + '\n', encoding='utf-8')
        raise


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        sys.exit(1)
