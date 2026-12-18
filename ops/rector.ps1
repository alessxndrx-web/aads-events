$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$base = Split-Path $repo -Parent
$old = $env:PYTHONPATH
try {
    $env:PYTHONPATH = "$base/deps20;$base/security;$base/clean;$base/.extra;$base/.deps"
    python -X utf8 "$repo/scripts/alta_rector.py"
    if ($LASTEXITCODE -ne 0) { throw 'Alta incompleta. Verificar estado antes de reintentar.' }
} finally { $env:PYTHONPATH = $old }
