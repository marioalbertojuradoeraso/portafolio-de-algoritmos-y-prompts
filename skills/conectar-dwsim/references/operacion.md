# Operación y recuperación

## Alcance y requisitos

Windows 10/11 x64, conexión a internet, espacio para código, paquetes y compilación (prever varios GB), un agente instalado e iniciado. Puede aparecer UAC para Git o .NET y aprobación para herramientas: no se eliminan estos pasos con la skill. Python 3.11+ se utiliza como cliente de prueba y coordinador, sin paquetes pip. El bootstrap instala Python 3.12 por winget si falta. No instala ni configura cuentas de los agentes.

El motor se compila desde código oficial fijado. La ruta de datos por defecto es `%LOCALAPPDATA%\DWSIM-MCP-Aula`, sin depender del nombre del usuario. El código fuente queda en `source` y el servidor en `server`. El ZIP GUI de DWSIM 10.2.11 que se probó en esta sesión no traía el ejecutable MCP. No volver a descargarlo para buscarlo.

## Rutas y clientes

Claude: registro de usuario con `claude mcp add --transport stdio --scope user dwsim -- <exe> --stdio`.
Codex: `codex mcp add dwsim -- <exe> --stdio`, configuración de usuario respaldada antes de agregar.
OpenCode: `opencode.json` en el proyecto de simulaciones, entrada `mcp.dwsim` de tipo `local`; comando como arreglo, `enabled: true`, timeout de 180000 ms. No tocar una configuración JSONC existente automáticamente. Abrir OpenCode desde la carpeta de simulaciones.

El servidor no controla una ventana DWSIM ya abierta: usa una instancia del motor sin interfaz. Para ver el resultado, abrir el `.dwxmz` con DWSIM compatible, preferentemente 10.2.11. La verificación de reapertura del instalador es por MCP, no una prueba de la interfaz de una versión anterior.

## Diagnóstico

- `unvell` / `IWorkbook` / `ReoGridAvalonia.csproj` ausente: inicializar submódulos recursivos antes de compilar.
- Advertencias NU1701 no prueban fallo ni éxito; exigir código de salida cero, ejecutable existente y prueba numérica.
- `Stdio transport ready`: el servidor espera JSON-RPC por stdin. No iniciar manualmente cuando lo gestiona el agente.
- PATH tras instalación: el instalador busca rutas oficiales; si aún falta un comando, abrir terminal nueva y repetir.
- MCP dwsim existente en otra ruta: conservarlo. Pasar `-Server` y validar, o resolver el conflicto explícitamente con el usuario.
- `.jsonc` de OpenCode: integrar mediante el agente sin perder comentarios; el instalador se detiene antes de sobrescribir.
- Fuentes modificadas o commit inesperado: usar otra raíz con `-Root`, sin borrar trabajo.
- Ejemplo aislado: `STREAM_DANGLING` es esperado solo para este caso; conservar el hallazgo y exigir corriente calculada. No ignorar otros hallazgos. No prometer que el aviso desaparezca con cualquier conexión.
- Densidad inesperada o paquete ausente: detener y conservar registros. No sustituir el paquete para forzar éxito.

Registros: `compilacion.log` bajo la raíz; `instalacion-dwsim.log`, `dwsim-mcp.log` y reportes JSON en simulaciones. No publicar registros que contengan datos de alumnos o rutas privadas sin revisarlos.

## Validación y límites

La sesión original comprobó en un Windows real la compilación, registro de Claude Code, herramientas, cálculo de agua (997,05 kg/m³, vapor cero) y guardado. Eso valida el procedimiento original, no todas las ramas del nuevo instalador. Las pruebas automatizadas incluidas usan un servidor simulado y no sustituyen una ejecución completa de instalación en Windows limpio ni pruebas reales con Codex y OpenCode. Ejecutar `python scripts/test_instalar.py` para comprobar errores RPC, timeout, guardado/reapertura y validación numérica sin modificar el equipo.

## Fuentes

- Código oficial fijado: https://github.com/DanWBR/dwsim10/tree/v10.2.11/tools/DWSIM.MCPServer
- Tutorial: https://dwsim.org/tutorials/en/beginner/01-your-first-simulation.html
- Codex MCP: https://developers.openai.com/codex/mcp
- Codex skills: https://developers.openai.com/codex/skills
- OpenCode MCP: https://docs.opencode.ai/docs/mcp-servers/
- OpenCode skills: https://docs.opencode.ai/docs/skills/
- .NET SDK: https://dotnet.microsoft.com/en-us/download/dotnet/10.0
