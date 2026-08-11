$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
git status --short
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
