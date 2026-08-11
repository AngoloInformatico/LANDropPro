param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^\d+\.\d+\.\d+$')]
    [string]$Version
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

function Update-TextFile {
    param(
        [Parameter(Mandatory = $true)][string]$RelativePath,
        [Parameter(Mandatory = $true)][string]$Pattern,
        [Parameter(Mandatory = $true)][string]$Replacement
    )
    $path = Join-Path $root $RelativePath
    $content = [IO.File]::ReadAllText($path)
    $updated = [regex]::Replace($content, $Pattern, $Replacement)
    if ($updated -eq $content) {
        throw "Versione non aggiornata in ${RelativePath}: pattern non trovato o valore già presente."
    }
    [IO.File]::WriteAllText($path, $updated, [Text.UTF8Encoding]::new($false))
}

$current = [IO.File]::ReadAllText((Join-Path $root 'VERSION')).Trim()
if ([version]$Version -le [version]$current) {
    throw "La nuova versione $Version deve essere maggiore di $current."
}

Update-TextFile 'pyproject.toml' '(?m)^version = "[^"]+"' "version = `"$Version`""
Update-TextFile 'backend/app/core/config.py' '(?m)^    version: str = "[^"]+"' "    version: str = `"$Version`""
Update-TextFile 'backend/app/desktop.py' 'AlexLignola\.LANDropPro\.\d+\.\d+\.\d+' "AlexLignola.LANDropPro.$Version"
Update-TextFile 'frontend/package.json' '(?m)^(  "version": ")[^"]+' "`${1}$Version"
Update-TextFile 'frontend/package-lock.json' '(?s)^(\{\s*"name": "landrop-pro-client",\s*"version": ")[^"]+' "`${1}$Version"
Update-TextFile 'frontend/package-lock.json' '(?s)("": \{\s*"name": "landrop-pro-client",\s*"version": ")[^"]+' "`${1}$Version"
Update-TextFile 'README.md' 'versione-\d+\.\d+\.\d+-6858e8' "versione-$Version-6858e8"
Update-TextFile 'README.md' '\*\*Versione attuale: \d+\.\d+\.\d+' "**Versione attuale: $Version"
$releaseDate = Get-Date -Format 'yyyy-MM-dd'
Update-TextFile 'docs/changelog.md' '(?m)^# Changelog\r?\n' "# Changelog`n`n## $Version — $releaseDate`n`n- aggiornamento release;`n"
[IO.File]::WriteAllText((Join-Path $root 'VERSION'), "$Version`n", [Text.UTF8Encoding]::new($false))

Write-Host "Versione aggiornata da $current a $Version in tutti i file richiesti."
