[CmdletBinding()]
param(
    [ValidateSet('auto','claude','codex','opencode')][string]$Agent = 'auto',
    [string]$Workspace = '',
    [string]$Root = '',
    [string]$Server = ''
)
$ErrorActionPreference = 'Stop'
if ([Environment]::OSVersion.Platform -ne 'Win32NT' -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
    throw 'Este instalador admite Windows x64. No ejecutar en WSL, Linux, macOS o ARM.'
}
function Find-Python {
    $candidates = @()
    foreach ($name in @('python','python3')) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) { $candidates += $cmd.Source }
    }
    $candidates += (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe')
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            try {
                & $candidate -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)' 2>$null
                if ($LASTEXITCODE -eq 0) { return $candidate }
            } catch { continue }
        }
    }
    return $null
}
$pythonExe = Find-Python
if (-not $pythonExe) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw 'Falta winget: instalar App Installer de Microsoft y repetir.'
    }
    & winget install --id Python.Python.3.12 --exact --source winget --scope user
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo instalar Python.' }
    $pythonExe = Find-Python
    if (-not $pythonExe) { throw 'Cerrar y abrir la terminal y repetir: Python no esta disponible.' }
}
$arguments = @((Join-Path $PSScriptRoot 'instalar.py'), '--agent', $Agent)
if ($Workspace) { $arguments += @('--workspace', $Workspace) }
if ($Root) { $arguments += @('--root', $Root) }
if ($Server) { $arguments += @('--server', $Server) }
& $pythonExe @arguments
if ($LASTEXITCODE -ne 0) { throw 'La instalacion no se completo. Revisar el mensaje ERROR y los registros.' }
