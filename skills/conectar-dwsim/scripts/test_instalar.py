"""Pruebas sin instalaciones, red o cuentas reales; servidor MCP simulado."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import instalar as m

RESULT = {'temperature_K': 298.15, 'pressure_Pa': 101325, 'mass_flow_kg_s': 1,
          'phases': [{'name': 'Liquid1', 'fraction': 1, 'density_kg_m3': 997.05},
                     {'name': 'Vapor', 'fraction': 0, 'density_kg_m3': 0}]}
TOOLS = ['dwsim_flowsheet_create', 'dwsim_thermo_add_compounds', 'dwsim_thermo_list_property_packages', 'dwsim_thermo_set_property_package', 'dwsim_stream_add_material', 'dwsim_solve_run', 'dwsim_stream_get_results', 'dwsim_flowsheet_save', 'dwsim_flowsheet_close', 'dwsim_flowsheet_load', 'dwsim_flowsheet_list_objects']


def fake(mode):
    for line in sys.stdin:
        req = json.loads(line)
        if 'id' not in req:
            continue
        if mode == 'timeout':
            time.sleep(3)
            continue
        response = {'jsonrpc': '2.0', 'id': req['id']}
        if mode == 'rpc-error':
            response['error'] = {'code': -32000, 'message': 'fallo simulado'}
        elif req['method'] == 'initialize':
            response['result'] = {'protocolVersion': '2024-11-05'}
        elif req['method'] == 'tools/list':
            response['result'] = {'tools': [{'name': n} for n in TOOLS]}
        else:
            name = req['params']['name']
            args = req['params']['arguments']
            val = {}
            if name in ['dwsim_flowsheet_create', 'dwsim_flowsheet_load']:
                val = {'flowsheet_id': 'test'}
            elif name == 'dwsim_thermo_list_property_packages':
                val = {'property_packages': ['Steam Tables (IAPWS-IF97)']}
            elif name == 'dwsim_solve_run':
                val = {'ok': True, 'error_count': 0, 'objects': [{'name': 'Agua', 'calculated': True}], 'findings': [{'code': 'STREAM_DANGLING', 'severity': 'blocker'}]}
                if mode == 'solver-error':
                    val['ok'] = False
                if mode == 'unexpected-finding':
                    val['findings'].append({'code': 'FEED_NO_FLOW'})
            elif name == 'dwsim_stream_get_results':
                val = copy.deepcopy(RESULT)
                if mode == 'bad-density':
                    val['phases'][0]['density_kg_m3'] = 0
            elif name == 'dwsim_flowsheet_save':
                if mode != 'no-save':
                    Path(args['filepath']).write_bytes(b'fake simulation')
                val = {'saved': args['filepath']}
            elif name == 'dwsim_flowsheet_list_objects':
                val = {'objects': [] if mode == 'bad-reopen' else [{'name': 'Agua'}]}
            response['result'] = {'content': [{'type': 'text', 'text': json.dumps(val)}]}
            if mode == 'tool-error':
                response['result']['isError'] = True
        print(json.dumps(response), flush=True)


class Tests(unittest.TestCase):
    def command(self, mode='ok'):
        return [sys.executable, str(Path(__file__).resolve()), '--fake', mode]

    def test_full_smoke_and_repeat_preserves_simulation(self):
        with tempfile.TemporaryDirectory(prefix='DWSIM espacios ') as folder:
            workspace = Path(folder)
            first = m.smoke(self.command(), workspace)
            second = m.smoke(self.command(), workspace)
            self.assertEqual(first['status'], 'passed')
            self.assertTrue(first['reopened'])
            self.assertNotEqual(first['saved'], second['saved'])
            self.assertEqual(len(list(workspace.glob('*.dwxmz'))), 2)
            self.assertTrue(list(workspace.glob('verificacion-dwsim.json.bak-*')))

    def test_failures_do_not_create_success_report(self):
        for mode in ['solver-error', 'unexpected-finding', 'bad-density', 'no-save', 'bad-reopen', 'tool-error']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as folder:
                with self.assertRaises(RuntimeError):
                    m.smoke(self.command(mode), Path(folder))
                self.assertFalse((Path(folder) / 'verificacion-dwsim.json').exists())

    def test_failed_rerun_cannot_leave_old_passed_report(self):
        with tempfile.TemporaryDirectory() as folder:
            workspace = Path(folder)
            m.smoke(self.command(), workspace)
            with self.assertRaises(RuntimeError):
                m.smoke(self.command('solver-error'), workspace)
            self.assertFalse((workspace / 'verificacion-dwsim.json').exists())
            self.assertTrue(list(workspace.glob('verificacion-dwsim.json.bak-*')))

    def test_rpc_error_and_timeout(self):
        for mode in ['rpc-error', 'timeout']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as folder:
                client = m.MCP(self.command(mode), Path(folder) / 'test.log', timeout=.2)
                try:
                    with self.assertRaises(RuntimeError):
                        client.request('initialize')
                finally:
                    client.close()
                self.assertIsNotNone(client.p.returncode)

    def test_numeric_validation(self):
        self.assertEqual(m.validate_results(RESULT)['density_kg_m3'], 997.05)
        for key, value in [('temperature_K', 25), ('pressure_Pa', 1), ('mass_flow_kg_s', float('nan'))]:
            result = copy.deepcopy(RESULT)
            result[key] = value
            with self.assertRaises(RuntimeError):
                m.validate_results(result)

    def test_opencode_preserves_other_servers_and_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            m.write_json(p / 'opencode.json', {'model': 'example', 'mcp': {'otro': {'type': 'remote'}}})
            with patch.object(m.shutil, 'which', return_value='opencode'):
                m.configure('opencode', p / 'server.exe', p)
            value = json.loads((p / 'opencode.json').read_text())
            self.assertEqual(value['model'], 'example')
            self.assertIn('otro', value['mcp'])
            self.assertEqual(value['mcp']['dwsim']['command'], [str(p / 'server.exe'), '--stdio'])
            self.assertTrue(list(p.glob('*.bak-*')))

    def test_opencode_conflict_and_jsonc_are_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            m.write_json(p / 'opencode.json', {'mcp': {'dwsim': {'command': ['other']}}})
            original = (p / 'opencode.json').read_bytes()
            with patch.object(m.shutil, 'which', return_value='opencode'):
                with self.assertRaises(RuntimeError):
                    m.configure('opencode', p / 'server.exe', p)
                (p / 'opencode.jsonc').write_text('// settings')
                with self.assertRaises(RuntimeError):
                    m.configure('opencode', p / 'server.exe', p)
            self.assertEqual((p / 'opencode.json').read_bytes(), original)

    def test_cli_conflict_does_not_modify(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            old = subprocess.CompletedProcess([], 0, stdout='different.exe', stderr='')
            for agent in ['claude', 'codex']:
                with self.subTest(agent=agent), patch.object(m.shutil, 'which', return_value=agent), patch.object(m.subprocess, 'run', return_value=old), patch.object(m, 'run') as run:
                    with self.assertRaises(RuntimeError):
                        m.configure(agent, p / 'server.exe', p)
                    run.assert_not_called()

    def test_cli_add_commands(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            absent = subprocess.CompletedProcess([], 1, stdout='', stderr='not found')
            for agent in ['claude', 'codex']:
                with self.subTest(agent=agent), patch.object(m.shutil, 'which', return_value=agent), patch.object(m.subprocess, 'run', return_value=absent), patch.object(m, 'run') as run, patch.object(m, 'backup'):
                    m.configure(agent, p / 'server.exe', p)
                    args = run.call_args_list[0].args[0]
                    self.assertEqual(args[:3], [agent, 'mcp', 'add'])
                    self.assertIn('dwsim', args)
                    self.assertEqual(args[-1], '--stdio')

    def test_unsupported_os_stops(self):
        with patch.object(sys, 'argv', ['instalar.py']), patch.object(sys, 'platform', 'linux'):
            with self.assertRaises(SystemExit):
                m.main()


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--fake':
        fake(sys.argv[2])
    else:
        unittest.main()
