$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if (Test-Path ../../.deps/django) {$env:PYTHONPATH=(Resolve-Path ../../.deps).Path}
if (!$env:AADS_SECRET) {$env:AADS_SECRET=python -c "import secrets; print(secrets.token_hex(50))"}
python manage.py migrate --noinput
if ($LASTEXITCODE) {throw 'Falló la migración'}
python manage.py collectstatic --noinput
if ($LASTEXITCODE) {throw 'Falló la preparación de recursos'}
python -m waitress --listen=127.0.0.1:8876 --threads=8 portal.wsgi:application
