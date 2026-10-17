# Portafolio de algoritmos y prompts

Recursos para aprender y trabajar con herramientas de inteligencia artificial aplicadas a ingeniería.

- [Conectar DWSIM con un agente de IA](#conectar-dwsim-con-un-agente-de-ia): guía para estudiantes y docentes.
- [Skills disponibles](skills/).
- [Otros prompts del portafolio](prompts/).

## Conectar DWSIM con un agente de IA

**¿Quieres pedirle a tu agente que construya y calcule una simulación?** La skill [conectar-dwsim](skills/conectar-dwsim/SKILL.md) ayuda a preparar esa conexión en tu computador.

Una **skill** es una carpeta de instrucciones y scripts que enseña al agente a realizar una tarea. **MCP** es el puente que permite al agente utilizar herramientas de DWSIM. Tú describes el proceso; el agente organiza las acciones y el motor de DWSIM hace los cálculos.

Por ejemplo: puedes pedir una corriente de agua a una temperatura determinada, resolverla y guardar el archivo. Después podrás trabajar con mezcladores, calentadores y otros equipos que admita el servidor. Cada simulación requiere revisar sus condiciones, modelos y resultados.

### ¿Qué automatiza?

- Comprueba requisitos e instala Python, Git y el SDK .NET 10 cuando faltan y winget está disponible.
- Descarga una versión fija del código oficial de DWSIM, incluidos sus componentes adicionales, y compila el servidor MCP.
- Registra el servidor para Claude Code, Codex CLI u OpenCode.
- Crea **Simulaciones_DWSIM** dentro de tu carpeta **Descargas**, respetando su ubicación real.
- Crea, resuelve, guarda y vuelve a abrir un ejemplo de agua.
- Instala la skill dentro del proyecto de simulaciones para futuras sesiones.

Conserva las simulaciones anteriores y respalda las configuraciones que modifica. Si encuentra otra configuración MCP con el mismo nombre, se detiene para revisarla.

### Antes de empezar

Necesitas:

1. **Windows 10 u 11 de 64 bits, arquitectura x64**. Este instalador no admite ARM, WSL, Linux ni macOS.
2. **Claude Code, Codex CLI u OpenCode instalado y con tu sesión iniciada** en el computador.
3. Internet y espacio libre de varios GB para descargas, código y compilación.
4. Disponibilidad de **winget** si faltan requisitos. Windows puede solicitar permiso para instalar.

La skill no crea cuentas ni incluye suscripciones a los agentes. La primera instalación puede tardar varios minutos.

### Forma recomendada: pedirlo al agente

Abre tu agente **en tu computador Windows**, con acceso a la terminal local. Copia y pega este mensaje completo:

```text
Lee la skill de este enlace y descarga sus archivos de forma segura.
Instala y configura DWSIM MCP para el agente que estoy usando.

https://github.com/marioalbertojuradoeraso/portafolio-de-algoritmos-y-prompts/tree/main/skills/conectar-dwsim

Crea Simulaciones_DWSIM dentro de mi carpeta Descargas.
Si ya tengo un servidor DWSIM MCP, revisa su configuración y reutilízalo
cuando corresponda, sin sobrescribir configuraciones diferentes.

Ejecuta la prueba del agua, verifica los resultados y comprueba que
el archivo se guarda y se vuelve a abrir.
Distingue entre prueba del servidor y conexión comprobada del agente.
Si necesito reiniciar el agente o aceptar un permiso, indícamelo.
Si ocurre un error, conserva los registros y explícame cómo continuar.
Respóndeme en español sencillo.
```

Si utilizas un chat sin acceso a tu terminal local, podrá orientarte, pero no instalar directamente en tu computador.

### ¿Cómo sé si funcionó?

En **Descargas → Simulaciones_DWSIM** deben aparecer:

| Archivo | Para qué sirve |
|---|---|
| `Primera_simulacion.dwxmz` | Simulación de agua guardada; si ya existía, se usa un nombre con fecha. |
| `verificacion-dwsim.json` | Resultados de la prueba del motor y comprobación de reapertura. |
| `instalacion-dwsim.json` | Confirmación de que el instalador completó sus etapas. |
| Archivos `.log` | Información para revisar problemas. |

El ejemplo utiliza agua pura a **25 °C, 101325 Pa y 1 kg/s**, con **Steam Tables (IAPWS-IF97)**. La prueba espera una densidad entre **995 y 999 kg/m³** y una fracción de vapor igual a cero dentro de la tolerancia definida.

La corriente aislada puede generar el hallazgo `STREAM_DANGLING`. El instalador conserva ese hallazgo y exige que el solver termine sin errores y que la corriente esté calculada. No ignora otros hallazgos.

**Después, abre una sesión nueva del agente desde la carpeta de simulaciones** y pídele:

```text
Comprueba la conexión con el MCP dwsim consultando sus herramientas.
No crees otra simulación todavía. Indícame si la conexión funciona.
```

La prueba directa del servidor y la conexión del agente son comprobaciones diferentes.

### ¿Cómo lo uso después?

Abre tu agente en **Simulaciones_DWSIM** y describe lo que quieres calcular. Por ejemplo:

```text
Usa el MCP dwsim. Carga Primera_simulacion.dwxmz desde esta carpeta.
Cambia la temperatura del agua a 50 °C y conserva la presión y el caudal.
Resuelve, explica el cambio de densidad y guarda una copia como Agua_50C.dwxmz,
sin sobrescribir mi simulación original.
```

El servidor trabaja con el motor de DWSIM **sin ventana**; no controla automáticamente una ventana del programa que tengas abierta. Para ver el diagrama, abre el archivo guardado con una versión compatible de la aplicación DWSIM. La aplicación gráfica se instala por separado.

### Si prefieres ejecutarlo manualmente

Descarga el repositorio con **Code → Download ZIP** y extrae sus archivos. Abre PowerShell en la carpeta `skills/conectar-dwsim` y ejecuta **solo el comando de tu agente**:

| Agente | Comando en PowerShell |
|---|---|
| Claude Code | `& .\scripts\instalar.ps1 -Agent claude` |
| Codex CLI | `& .\scripts\instalar.ps1 -Agent codex` |
| OpenCode | `& .\scripts\instalar.ps1 -Agent opencode` |

Si Windows bloquea el script, pide al agente que revise el mensaje y te guíe. No hace falta desactivar permanentemente la seguridad del equipo.

### Si algo falla

Copia el mensaje de error y pide ayuda al agente. Los registros están en la carpeta de simulaciones; el registro de compilación está en `%LOCALAPPDATA%\DWSIM-MCP-Aula\compilacion.log` cuando se usa la instalación predeterminada.

No borres configuraciones ni repitas instalaciones a ciegas. Antes de compartir registros, revisa si contienen rutas o datos personales.

### Estado de validación

El procedimiento original se comprobó con Claude Code en un Windows real: compilación, conexión, cálculo del agua y guardado. El instalador reutilizable pasó **10 pruebas locales con servidor simulado**, además de una comprobación de sintaxis PowerShell.

**La instalación completa en un Windows limpio y las conexiones reales con Codex y OpenCode siguen pendientes de validación.** No se garantiza ausencia de errores en todos los equipos.

Versión fijada: **DWSIM v10.2.11**, commit `770c46680c72e3966fc1ff2e31698d341ffba670`. La skill no cambia automáticamente a la versión más reciente.

[Instrucciones para el agente](skills/conectar-dwsim/SKILL.md) · [Detalles y recuperación](skills/conectar-dwsim/references/operacion.md) · [Tutorial oficial de DWSIM](https://dwsim.org/tutorials/en/beginner/01-your-first-simulation.html)
