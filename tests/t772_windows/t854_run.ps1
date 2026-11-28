param([int]$TimeoutSeconds=240)
$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$out=Join-Path $root 'out/t854'
$exe=Join-Path $out 'build-top/shadps4.exe'
if(!(Test-Path -LiteralPath $exe)){throw 'Replay has not linked'}
$run=Join-Path $out ('run-'+[DateTime]::UtcNow.ToString('yyyyMMddTHHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $run | Out-Null
# Portable path exists before upstream static initialization: avoid the account's shadPS4 data.
New-Item -ItemType Directory -Path (Join-Path $run 'user') | Out-Null
$manifest=Join-Path $root 'out/t772/capture/manifest.json'
$env:T8_SRT_PORTABLE_ONLY='1'
$env:VK_LAYER_PATH='C:\VulkanSDK\1.4.363.0\Bin'
$env:VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation'
$env:VK_LOADER_DEBUG='error,warn,layer'
$env:VK_LOADER_LAYERS_DISABLE='~implicit~'
Remove-Item Env:VK_DRIVER_FILES -ErrorAction SilentlyContinue
Remove-Item Env:VK_ICD_FILENAMES -ErrorAction SilentlyContinue
$receipt=@{exe=$exe;exe_sha256=(Get-FileHash -Algorithm SHA256 -LiteralPath $exe).Hash.ToLower();manifest=$manifest;target='0x56420000';validation=@{core=$true;sync=$true;gpuav=$false};start_utc=[DateTime]::UtcNow.ToString('o');run=$run}
$receipt.bank='PC with Switch shim';$receipt.T351=$false
Copy-Item $exe,(Join-Path (Split-Path $exe) 'shadps4.map') $run
Copy-Item (Join-Path $out 'configure-top.log'),(Join-Path $out 'build-top.log'),(Join-Path $out 'compile-audit.json'),(Join-Path $out 'pc_arena.cmake') $run
Copy-Item (Join-Path $root 'tests/t772_windows/t852_av.h'),(Join-Path $root 'tests/t772_windows/t853_pm4.h') $run
Copy-Item (Join-Path $out 'harness/main.cpp'),(Join-Path $out 'recipe.json') $run
$p=Start-Process -FilePath $exe -ArgumentList @($manifest,'0x56420000') -WorkingDirectory $run -WindowStyle Hidden -RedirectStandardOutput "$run/stdout.log" -RedirectStandardError "$run/stderr.log" -PassThru
$null=$p.Handle
$deadline=[DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
while(!$p.WaitForExit(1000)){if([DateTime]::UtcNow -gt $deadline){Stop-Process -Id $p.Id;$receipt.timeout=$true;break}}
$receipt.exit=$p.ExitCode;$receipt.finish_utc=[DateTime]::UtcNow.ToString('o')
$receipt | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath "$run/receipt.json" -Encoding UTF8
Write-Output "RUN=$run exit=$($receipt.exit) timeout=$($receipt.timeout)"
Get-ChildItem -LiteralPath $run -Filter '*.rgba' | ForEach-Object { Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName | Select-Object Hash,Path }
if($null -eq $receipt.exit){throw 'Process exit code unavailable'}
exit $receipt.exit
