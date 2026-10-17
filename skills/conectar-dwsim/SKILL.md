---
name: conectar-dwsim
description: Instalar, conectar y comprobar DWSIM MCP para Claude Code, Codex CLI u OpenCode en Windows x64. Usar para preparar simulaciones de ingeniería, configurar un aula, reparar una instalación MCP o ejecutar el ejemplo de agua con guardado y reapertura.
---

# Conectar DWSIM

Responder en español con mensajes breves. Ejecutar el trabajo en el computador Windows del usuario; no confundir el contenedor remoto con su equipo. Si no se dispone de acceso a su terminal local, indicar la limitación y guiar una instrucción a la vez. No prometer ausencia de errores.

## Instalar

1. Identificar el agente desde el que se invoca: `claude`, `codex` u `opencode`. Si no se puede identificar, preguntar solamente cuál desea configurar. Requerir que ese agente ya esté instalado e iniciado con la cuenta del estudiante; no instalar suscripciones, guardar claves ni cambiar permisos globales.
2. Leer `references/operacion.md`. Revisar `scripts/instalar.ps1` y `scripts/instalar.py` antes de ejecutarlos. El procedimiento instala Git, .NET SDK 10 y Python si faltan, compila código oficial y modifica solo la entrada MCP `dwsim` con respaldo. Respetar los controles del sistema y del agente.
3. Comprobar Windows x64 y red hacia GitHub, Microsoft y NuGet. Mantener versión DWSIM `v10.2.11`, commit `770c46680c72e3966fc1ff2e31698d341ffba670`. No sustituir automáticamente por latest.
4. Revisar si ya existe un MCP `dwsim` con `claude mcp get dwsim` o `codex mcp get dwsim --json`, o la configuración OpenCode. Si apunta a un ejecutable existente de DWSIM MCP, pasar `-Server` con su ruta para reutilizarlo. Comprobarlo con la prueba incluida; no sobrescribir una entrada distinta ni arrancar dos procesos manuales.
5. Desde la carpeta de esta skill ejecutar en PowerShell:

```powershell
& .\scripts\instalar.ps1 -Agent claude
```

Sustituir solo el agente cuando corresponda. Para reutilizar un servidor existente:

```powershell
& .\scripts\instalar.ps1 -Agent claude -Server 'RUTA_COMPLETA_DEL_EJECUTABLE'
```

Si Python 3.11+ ya está disponible, también se puede ejecutar `python scripts/instalar.py --agent claude`. No cambiar permanentemente ExecutionPolicy; si Windows bloquea scripts y el usuario permite su ejecución, usar una excepción de proceso para este archivo revisado, sin deshabilitar seguridad del equipo.

6. Esperar a que finalice; no interpretar `Stdio transport ready` como un bloqueo. La prueba usa JSON-RPC directamente y termina su propio proceso, sin consumir tokens de IA. No ejecutar `--help` en el servidor: esa versión inicia stdio y espera mensajes.
7. Verificar `instalacion-dwsim.json` y `verificacion-dwsim.json` en la carpeta de simulaciones. Exigir estado `passed`, solver sin errores, corriente calculada, densidad 995–999 kg/m³, vapor cero, archivo guardado y reabierto. Un fallo no se convierte en éxito porque el servidor registre herramientas.
8. Abrir una sesión nueva del agente en la carpeta creada. Consultar herramientas de solo lectura con el MCP del agente para comprobar también la conexión cliente-servidor. Si requiere reinicio o aprobación local, explicar el paso pendiente; no afirmar que el agente actual ya ve una configuración recién escrita.

## Resultado

El instalador usa Descargas reales del usuario, incluida redirección, y crea `Simulaciones_DWSIM`. Guarda el ejemplo `Primera_simulacion.dwxmz`, con sufijo si ya existe, y reportes JSON y registros. Instala esta skill dentro del proyecto en `.claude/skills`, `.agents/skills` o `.opencode/skills` según el agente.

Distinguir tres resultados: servidor construido; prueba directa aprobada; conexión del agente comprobada. Reportar cada uno con evidencia. No afirmar que se probó la interfaz gráfica si solo se comprobó reapertura por MCP.

## Simular después

Descubrir esquemas de herramientas reales. Crear o cargar flowsheet → agregar compuestos → elegir paquete → agregar corrientes/equipos → conectar → comprobar → resolver → leer → guardar. Usar unidades SI explícitas. Guardar antes de cerrar la sesión: los identificadores MCP se pierden al reiniciar. Revisar balances y hallazgos, y no inventar resultados.

## Distribuir

Repositorio de distribución: `marioalbertojuradoeraso/portafolio-de-algoritmos-y-prompts`, carpeta `skills/conectar-dwsim`. Si aún no está publicada, no presentar esa URL como entrega disponible.

Para instalar desde el enlace sin Git, el agente puede descargar el ZIP del repositorio desde GitHub con PowerShell, extraerlo en una carpeta nueva temporal, leer esta skill y ejecutar su instalador. Nunca ejecutar una respuesta HTML como script ni sobrescribir una carpeta existente al extraer. Después del primer arranque, la skill queda instalada en el proyecto.

No modificar archivos ajenos ni redistribuir binarios de DWSIM en esta skill. La GUI de DWSIM es opcional y se instala por separado si se desea abrir visualmente el archivo. El motor MCP se ejecuta sin ventana.
