param([string]$OutputRoot = 'V:/masseffect/me1-sw2/out/t2837')
$ErrorActionPreference = 'Stop'
$runRoot = Join-Path $OutputRoot ([Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $runRoot | Out-Null
$fixture = Join-Path $runRoot 'premature.ps1'
@'
Write-Output 'fixture-started; final evidence intentionally absent'
[Console]::Error.WriteLine('fixture exits prematurely')
Start-Sleep -Milliseconds 500
exit 7
'@ | Set-Content -LiteralPath $fixture -Encoding UTF8
$watch = Join-Path $PSScriptRoot 'supervise.ps1'
$evidence = Join-Path $runRoot 'lost'
$clock = [Diagnostics.Stopwatch]::StartNew()
& powershell.exe -NoProfile -File $watch -Executable powershell.exe -ChildArguments "-NoProfile -File `"$fixture`"" -Evidence $evidence -StaleSeconds 2 -PollMilliseconds 50
$watchExit = $LASTEXITCODE
$result = Get-Content -Raw (Join-Path $evidence 'result.json') | ConvertFrom-Json
$identity = Get-Content -Raw (Join-Path $evidence 'started.json') | ConvertFrom-Json
if ($watchExit -ne 3 -or $result.state -ne 'LOST' -or -not $result.child_absent -or $result.stale_age_seconds -lt 2 -or $result.exit_code -ne 7) { throw 'LOST gate failed' }
if ($identity.child_pid -eq $identity.supervisor_pid -or -not $identity.child_executable -or $result.auto_restart) { throw 'Identity/restart gate failed' }
if ((Get-Content -Raw (Join-Path $evidence 'stdout.log')) -notmatch 'fixture-started') { throw 'stdout lost' }
if ((Get-Content -Raw (Join-Path $evidence 'stderr.log')) -notmatch 'prematurely') { throw 'stderr lost' }
if (Test-Path (Join-Path $evidence 'complete.json')) { throw 'Unexpected completion evidence' }
@{ task='T2837'; status='PASS'; run=$runRoot; seconds=$clock.Elapsed.TotalSeconds; result=$result; identity=$identity; source_sha256=(Get-FileHash $watch).Hash } | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $runRoot 'test.json') -Encoding UTF8
Write-Output "PASS LOST after stale+absent; evidence=$runRoot"
