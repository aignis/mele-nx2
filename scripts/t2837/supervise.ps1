param(
 [Parameter(Mandatory=$true)][string]$Executable,
 [string]$ChildArguments = '',
 [Parameter(Mandatory=$true)][string]$Evidence,
 [int]$StaleSeconds = 30,
 [int]$PollMilliseconds = 1000
)
$ErrorActionPreference = 'Stop'
if ($StaleSeconds -lt 1 -or $PollMilliseconds -lt 10) { throw 'Invalid polling limits' }
if (Test-Path -LiteralPath $Evidence) { throw 'Use a new evidence directory for each run' }
$dest = New-Item -ItemType Directory -Path $Evidence -ErrorAction Stop
# Reused verbatim from out/t1309/supervise_windows.ps1: same-directory temp + rename.
function Save-Json($Name, $Value) {
 $target = Join-Path $dest $Name
 $Value | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath ($target + '.tmp') -Encoding UTF8
 Move-Item -LiteralPath ($target + '.tmp') -Destination $target -Force
}
$started = [DateTime]::UtcNow
$info = New-Object System.Diagnostics.ProcessStartInfo
$info.FileName = (Get-Command $Executable -ErrorAction Stop).Source
$info.Arguments = $ChildArguments
$info.UseShellExecute = $false
$info.CreateNoWindow = $true
$info.RedirectStandardOutput = $true
$info.RedirectStandardError = $true
$child = New-Object System.Diagnostics.Process
$child.StartInfo = $info
try {
 if (-not $child.Start()) { throw 'Child failed to start' }
 $identity = @{
  supervisor_pid=$PID; supervisor_executable=(Get-Process -Id $PID).Path
  child_pid=$child.Id; child_executable=$info.FileName
  child_started=$child.StartTime.ToUniversalTime().ToString('o')
  arguments=$ChildArguments; started=$started.ToString('o')
  stale_seconds=$StaleSeconds; auto_restart=$false
  completion_contract='Child writes complete.json in evidence directory after durable final result; process must also exit with code zero.'
 }
 Save-Json 'started.json' $identity
 $stdout = [System.IO.File]::Create((Join-Path $dest 'stdout.log'))
 $stderr = [System.IO.File]::Create((Join-Path $dest 'stderr.log'))
 $outTask = $child.StandardOutput.BaseStream.CopyToAsync($stdout)
 $errTask = $child.StandardError.BaseStream.CopyToAsync($stderr)
 $lastSeen = [DateTime]::UtcNow
 while ($true) {
  $now = [DateTime]::UtcNow
  # HasExited refers to this process handle, so PID reuse cannot mask its exit.
  $absent = $child.HasExited
  if (-not $absent) { $lastSeen = $now }
  $age = ($now - $lastSeen).TotalSeconds
  $state = 'RUNNING'
  if ($absent) {
   $state = 'AWAITING_FINAL_STATE'
   if ((Test-Path -LiteralPath (Join-Path $dest 'complete.json')) -and $child.ExitCode -eq 0) {
    # Invalid or half-written completion evidence never counts as success.
    try { $null = Get-Content -Raw -LiteralPath (Join-Path $dest 'complete.json') | ConvertFrom-Json; $state = 'COMPLETED' } catch { }
   }
   if ($state -ne 'COMPLETED' -and $age -ge $StaleSeconds) { $state = 'LOST' }
  }
  $status = @{
   state=$state; supervisor_pid=$PID; child_pid=$child.Id
   child_executable=$info.FileName; child_absent=$absent
   last_child_seen_utc=$lastSeen.ToString('o'); stale_age_seconds=$age
   utc=$now.ToString('o'); stale_seconds=$StaleSeconds; auto_restart=$false
  }
  Save-Json 'heartbeat.json' $status
  if ($state -eq 'LOST' -or $state -eq 'COMPLETED') { break }
  Start-Sleep -Milliseconds $PollMilliseconds
 }
 $child.WaitForExit()
 $outTask.Wait(); $errTask.Wait(); $stdout.Dispose(); $stderr.Dispose()
 $status.exit_code=$child.ExitCode
 $status.note='LOST means absent process and stale state without a successful finalization; it does not identify or prevent external termination.'
 Save-Json 'result.json' $status
 if ($state -eq 'LOST') { exit 3 }
} catch {
 Save-Json 'error.json' @{ error=$_.ToString(); utc=[DateTime]::UtcNow.ToString('o') }
 throw
}
