# One invocation of the unchanged replay runner; archive the exact linked artifacts first.
$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$out=Join-Path $root 'out/t772';$build=Join-Path $out 'build'
$archive=Join-Path $root ('out/t853/trial-'+[DateTime]::UtcNow.ToString('yyyyMMddTHHmmss'))
New-Item -ItemType Directory -Path $archive | Out-Null
Copy-Item "$build/shadps4.exe","$build/shadps4.map","$out/build.log" $archive
Copy-Item "$out/harness/main.cpp","$PSScriptRoot/t852_av.h","$PSScriptRoot/t853_pm4.h","$PSScriptRoot/t853_ranges.inc" $archive
$exeHash=(Get-FileHash "$archive/shadps4.exe" -Algorithm SHA256).Hash.ToLower()
$output=& powershell -NoProfile -File "$PSScriptRoot/run.ps1" -TimeoutSeconds 120
$rc=$LASTEXITCODE
$output | Set-Content "$archive/runner.log"
$output | ForEach-Object {Write-Output $_}
$line=$output | Where-Object {$_ -match '^RUN='} | Select-Object -Last 1
if($line -notmatch '^RUN=(.*) exit='){throw 'Runner did not supply run directory'}
$run=$matches[1];$receipt=Get-Content "$run/receipt.json" -Raw | ConvertFrom-Json
if($receipt.exe_sha256 -ne $exeHash){throw 'Executed binary differs from archive'}
@{run=$run;exit=$rc;command=@($receipt.exe,$receipt.manifest,$receipt.target);exe_sha256=$exeHash;map_sha256=(Get-FileHash "$archive/shadps4.map" -Algorithm SHA256).Hash.ToLower();archive=$archive} | ConvertTo-Json -Depth 4 | Set-Content "$archive/trial.json" -Encoding UTF8
Copy-Item "$run/stdout.log","$run/stderr.log","$run/receipt.json" $archive
Write-Output "ARCHIVE=$archive"
exit $rc
