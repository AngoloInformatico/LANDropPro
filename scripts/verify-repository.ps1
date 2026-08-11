$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
git status --short
$expectedVersion = (Get-Content -LiteralPath (Join-Path $root 'VERSION') -Raw).Trim()
$pyprojectVersion = [regex]::Match((Get-Content -LiteralPath (Join-Path $root 'pyproject.toml') -Raw), '(?m)^version = "([^"]+)"').Groups[1].Value
$configVersion = [regex]::Match((Get-Content -LiteralPath (Join-Path $root 'backend\app\core\config.py') -Raw), '(?m)^    version: str = "([^"]+)"').Groups[1].Value
$desktopVersion = [regex]::Match((Get-Content -LiteralPath (Join-Path $root 'backend\app\desktop.py') -Raw), 'AlexLignola\.LANDropPro\.(\d+\.\d+\.\d+)').Groups[1].Value
$package = Get-Content -LiteralPath (Join-Path $root 'frontend\package.json') -Raw | ConvertFrom-Json
$packageLock = Get-Content -LiteralPath (Join-Path $root 'frontend\package-lock.json') -Raw | ConvertFrom-Json -AsHashtable
$readme = Get-Content -LiteralPath (Join-Path $root 'README.md') -Raw
$changelog = Get-Content -LiteralPath (Join-Path $root 'docs\changelog.md') -Raw
$versions = @($pyprojectVersion, $configVersion, $desktopVersion, $package.version, $packageLock['version'], $packageLock['packages']['']['version'])
if ($versions | Where-Object { $_ -ne $expectedVersion }) {
    throw "Versioni non allineate. Esegui scripts\bump-version.ps1 -Version X.Y.Z. Attesa: $expectedVersion; trovate: $($versions -join ', ')."
}
if ($readme -notmatch "versione-$([regex]::Escape($expectedVersion))-6858e8" -or $readme -notmatch "Versione attuale: $([regex]::Escape($expectedVersion))") {
    throw "La versione $expectedVersion non è allineata nel README."
}
if ($changelog -notmatch "(?m)^## $([regex]::Escape($expectedVersion))\b") {
    throw "La versione $expectedVersion non è presente nel changelog."
}
if (-not (git check-ignore Codex_Readme.md)) {
    throw 'Codex_Readme.md non risulta escluso da Git.'
}
$exe = Join-Path $root 'dist\LANDropPro.exe'
if ((Test-Path $exe) -and (git check-ignore $exe)) {
    throw 'L eseguibile distribuibile non deve essere escluso da Git.'
}
$binaryExtensions = @('.exe', '.ico', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.woff', '.woff2')
$repositoryFiles = git ls-files --cached --others --exclude-standard |
    Where-Object { $_ -and ($binaryExtensions -notcontains [IO.Path]::GetExtension($_).ToLowerInvariant()) } |
    ForEach-Object { Join-Path $root $_ }
$suspicious = $repositoryFiles |
    Select-String -Pattern 'AKIA[0-9A-Z]{16}|BEGIN (RSA|OPENSSH|PRIVATE) KEY|ghp_[A-Za-z0-9]+' -List
if ($suspicious) { throw 'Possibile segreto trovato nel repository.' }
Write-Host 'Verifica repository superata.'
Pop-Location
$global:LASTEXITCODE = 0
