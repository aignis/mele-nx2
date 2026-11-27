param([Parameter(Mandatory=$true)][string]$Python, [Parameter(Mandatory=$true)][string]$Export, [Parameter(Mandatory=$true)][string]$Output, [Parameter(Mandatory=$true)][string]$BuildRoot)
$ErrorActionPreference = 'Stop'
if ((Test-Path $Output) -and (Get-ChildItem -Force $Output)) { throw 'Output must be a new empty delivery directory' }
$info = Get-Content -Raw (Join-Path $Export 'export.json') | ConvertFrom-Json
$source = Join-Path $Export $info.entry
if ((Get-FileHash $source -Algorithm SHA256).Hash.ToLower() -ne $info.source_sha256) { throw 'Export source hash mismatch' }
& $Python -m PyInstaller --version
if ($LASTEXITCODE -ne 0) { throw 'Install pinned requirements in an isolated environment first' }
New-Item -ItemType Directory -Force $Output,$BuildRoot | Out-Null
& $Python -m PyInstaller --noconfirm --clean --onefile --console --name ME1-Preparador --distpath $Output --workpath (Join-Path $BuildRoot 'work') --specpath $BuildRoot $source
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
$exe = Get-Item (Join-Path $Output 'ME1-Preparador.exe')
$receipt = [ordered]@{source=$info; executable_sha256=(Get-FileHash $exe.FullName -Algorithm SHA256).Hash.ToLower(); executable_bytes=$exe.Length; python=(& $Python --version); environment=(& $Python -m pip freeze); command=@($Python,'-m','PyInstaller','--noconfirm','--clean','--onefile','--console','--name','ME1-Preparador','--distpath',$Output,'--workpath',(Join-Path $BuildRoot 'work'),'--specpath',$BuildRoot,$source)}
$receipt | ConvertTo-Json -Depth 12 | Set-Content -Encoding UTF8 (Join-Path $Output 'build-receipt.json')
Copy-Item -Recurse (Join-Path $Export 'resources') $Output
Copy-Item (Join-Path $Export 'scripts/build-importer.ps1'),(Join-Path $Export 'scripts/prepare-exe-requirements.txt'),(Join-Path $Export 'docs/importer.txt') $Output
