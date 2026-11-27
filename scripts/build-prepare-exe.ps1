param([Parameter(Mandatory=$true)][string]$Python, [Parameter(Mandatory=$true)][string]$Source, [Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference = 'Stop'
& $Python -m PyInstaller --version
if ($LASTEXITCODE -ne 0) { throw 'Install pinned requirements in an isolated environment first' }
& $Python -m PyInstaller --noconfirm --clean --onefile --console --name ME1-Preparador --distpath $Output --workpath (Join-Path $Output 'build') --specpath $Output $Source
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
