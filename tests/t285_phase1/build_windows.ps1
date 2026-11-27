param([Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference = 'Stop'
$compiler = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
if (!(Test-Path -LiteralPath $compiler)) { throw 'Falta compilador .NET Framework 4 csc.exe; no se instala automaticamente.' }
New-Item -ItemType Directory -Force -Path $Output | Out-Null
$target = Join-Path (Resolve-Path $Output) 'T285-Qemu.exe'
& $compiler /nologo /target:winexe /reference:System.Windows.Forms.dll "/out:$target" (Join-Path $PSScriptRoot 'Launcher.cs')
if ($LASTEXITCODE -ne 0) { throw 'Fallo al compilar el lanzador' }
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'launcher.py') -Destination $Output
Get-FileHash -Algorithm SHA256 -LiteralPath $target
