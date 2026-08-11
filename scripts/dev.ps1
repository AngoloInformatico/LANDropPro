$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { $python = 'python' }
Start-Process -FilePath $python -ArgumentList 'backend\app\main.py' -WorkingDirectory $root -WindowStyle Normal
Push-Location (Join-Path $root 'frontend'); npm run dev; Pop-Location
