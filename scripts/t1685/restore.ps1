$ErrorActionPreference = 'Stop'
$taskOut = 'V:/masseffect/me1-sw2/out/128c-crash-ab'
$heartbeatPath = Join-Path $taskOut 'retention-heartbeat.json'
$live = $false
if (Test-Path -LiteralPath $heartbeatPath) {
    $heartbeat = Get-Content -LiteralPath $heartbeatPath -Raw | ConvertFrom-Json
    $live = (([DateTimeOffset]::UtcNow - [DateTimeOffset]::Parse($heartbeat.utc)).TotalSeconds -lt 30)
}
if (-not $live) {
    $keeper = Start-Process -FilePath wsl.exe -ArgumentList @('-d','Ubuntu','--','python3','/mnt/v/masseffect/me1-sw2/out/128c-crash-ab/restore-sources.py','--hold') -WindowStyle Hidden -RedirectStandardOutput (Join-Path $taskOut 'retention-holder.stdout') -RedirectStandardError (Join-Path $taskOut 'retention-holder.stderr') -PassThru
    Write-Output "WSL retention holder Windows PID: $($keeper.Id)"
}
& wsl.exe -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/128c-crash-ab/restore-sources.py
exit $LASTEXITCODE
