param([switch]$Simulated)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$exe = Join-Path $root 'out\me1-replay\me1_replay.exe'
$frame = 'C:\Temp\me1_frame.pm4'
$sequence = 'C:\Temp\me1_seq'
$worktree = 'C:\Users\halco\AppData\Local\RelevoHost\data\worktrees\me1-sw2-f2c060'
$created = @()
$process = $null
try {
    if (!(Test-Path -LiteralPath $exe)) { throw "Missing executable: $exe" }
    $frameExists = Test-Path -LiteralPath $frame
    $seqExists = Test-Path -LiteralPath $sequence
    if ($frameExists -ne $seqExists) { throw 'Live channel is incomplete; leaving existing files untouched.' }
    if ($Simulated -and $frameExists) { throw 'Live channel exists; refusing to replace it for simulation.' }

    $process = Start-Process -FilePath $exe -ArgumentList '--live' -WorkingDirectory $root -PassThru
    $windowReady = $false
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        $process.Refresh()
        if ($process.HasExited) { throw "me1_replay exited before opening a window: $($process.ExitCode)" }
        if ($process.MainWindowHandle -ne [IntPtr]::Zero) { $windowReady = $true; break }
        Start-Sleep -Milliseconds 500
    }
    if (!$windowReady) { throw 'Replay window did not become available within 30 seconds' }
    if (!$frameExists) {
        $sourceFrame = Join-Path $worktree 'out\gnm\me1_frame.pm4'
        $sourceSeq = Join-Path $worktree 'out\gnm\me1_seq'
        if (!$Simulated -and (Test-Path -LiteralPath $sourceFrame) -and (Test-Path -LiteralPath $sourceSeq)) {
            Copy-Item -LiteralPath $sourceFrame -Destination $frame
            $created += $frame
            Copy-Item -LiteralPath $sourceSeq -Destination $sequence
            $created += $sequence
        } else {
            $dcb = [IO.File]::ReadAllBytes((Join-Path $root 'out\gnm\submit_002_0_dcb.pm4'))
            $stream = [IO.File]::Open($frame, [IO.FileMode]::CreateNew)
            $created += $frame
            try {
                $header = [BitConverter]::GetBytes([uint32]$dcb.Length)
                $stream.Write($header, 0, $header.Length)
                $stream.Write($dcb, 0, $dcb.Length)
            } finally { $stream.Dispose() }
            $stream = [IO.File]::Open($sequence, [IO.FileMode]::CreateNew)
            $created += $sequence
            try { $stream.WriteByte(1) } finally { $stream.Dispose() }
        }
    }
    Start-Sleep -Seconds 5
    $process.Refresh()
    if ($process.HasExited) { throw "me1_replay exited early: $($process.ExitCode)" }
    $closeSent = $false
    for ($attempt = 0; $attempt -lt 30 -and !$closeSent; $attempt++) {
        $process.Refresh()
        if ($process.HasExited) { break }
        $closeSent = $process.CloseMainWindow()
        if (!$closeSent) { Start-Sleep -Milliseconds 500 }
    }
    if (!$closeSent) { throw 'Unable to send close to replay window' }
    if (!$process.WaitForExit(10000)) { throw 'Replay did not exit after close' }
    if ($process.ExitCode -ne 0) { throw "me1_replay exit code: $($process.ExitCode)" }
    Write-Host 'Live feed smoke test passed: process survived and closed cleanly.'
} finally {
    if ($process -and !$process.HasExited) {
        $process.CloseMainWindow() | Out-Null
        if (!$process.WaitForExit(10000)) {
            Write-Warning 'Clean close timed out; stopping the test process.'
            Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
            $process.WaitForExit()
        }
    }
    if (!$process -or $process.HasExited) {
        foreach ($path in $created) { Remove-Item -LiteralPath $path -ErrorAction SilentlyContinue }
    } else {
        Write-Warning 'Replay still running; leaving test channel files in place.'
    }
}
