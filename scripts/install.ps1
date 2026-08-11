$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$venv = Join-Path $root '.venv'
py -3.13 -m venv $venv
& (Join-Path $venv 'Scripts\python.exe') -m pip install -r (Join-Path $root 'backend\requirements.txt')
Push-Location (Join-Path $root 'frontend'); npm install; Pop-Location
Write-Host 'Installazione completata.'
