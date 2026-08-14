$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
git status --short
$expectedVersion = (Get-Content -LiteralPath (Join-Path $root 'VERSION') -Raw).Trim()
$pyprojectVersion = [regex]::Match((Get-Content -LiteralPath (Join-Path $root 'pyproject.toml') -Raw), '(?m)^version = "([^"]+)"').Groups[1].Value
$configVersion = [regex]::Match((Get-Content -LiteralPath (Join-Path $root 'backend\app\core\config.py') -Raw), '(?m)^    version: str = "([^"]+)"').Groups[1].Value
$desktopVersion = [regex]::Match((Get-Content -LiteralPath (Join-Path $root 'backend\app\desktop.py') -Raw), 'LANDropPro\.Desktop\.(\d+\.\d+\.\d+)').Groups[1].Value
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
foreach ($ignoredPath in @('Codex_Readme.md', 'Codex_Work/audit.txt', 'output/example.txt', 'dist/LANDropPro.exe', 'desktop.ini', 'shared/example.txt')) {
    git check-ignore --no-index $ignoredPath | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "$ignoredPath non risulta escluso da Git."
    }
}
$trackedLocalArtifacts = git ls-files | Where-Object {
    (Test-Path -LiteralPath (Join-Path $root $_)) -and (
        $_ -match '(^|/)(Codex_Work|output|build|dist|received|node_modules|__pycache__|\.pytest_cache|\.venv)/' -or
        $_ -match '(^|/)desktop\.ini$' -or
        $_ -match '\.(exe|msi|spec)$'
    )
}
if ($trackedLocalArtifacts) {
    throw "Artefatti locali ancora tracciati: $($trackedLocalArtifacts -join ', ')."
}
$binaryExtensions = @('.exe', '.ico', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.woff', '.woff2')
$repositoryFiles = git ls-files --cached --others --exclude-standard |
    Where-Object {
        $_ -and
        (Test-Path -LiteralPath (Join-Path $root $_)) -and
        ($binaryExtensions -notcontains [IO.Path]::GetExtension($_).ToLowerInvariant())
    } |
    ForEach-Object { Join-Path $root $_ }
$suspicious = if ($repositoryFiles) {
    Select-String -LiteralPath $repositoryFiles -Pattern 'AKIA[0-9A-Z]{16}|BEGIN (RSA|OPENSSH|PRIVATE) KEY|ghp_[A-Za-z0-9]+' -List
}
if ($suspicious) { throw 'Possibile segreto trovato nel repository.' }
$privacyFiles = $repositoryFiles | Where-Object { $_ -notmatch 'scripts[\\/]verify-repository\.(ps1|sh)$' }
$personalData = if ($privacyFiles) {
    Select-String -LiteralPath $privacyFiles -Pattern '(?i)[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}|C:[\\/]Users[\\/]|D:[\\/]01-PYTHON|\balexl\b|AngoloInformatico|Alex Lignola' |
        Where-Object { $_.Line -notmatch '(?i)Copyright 2026 Alex Lignola' }
}
if ($personalData) {
    $locations = $personalData | ForEach-Object { "$($_.Path):$($_.LineNumber)" }
    throw "Possibili riferimenti personali trovati: $($locations -join ', ')."
}
Write-Host 'Verifica repository superata.'
Pop-Location
$global:LASTEXITCODE = 0
