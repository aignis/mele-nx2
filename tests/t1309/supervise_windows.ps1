param(
 [string]$Root = '/home/icasula/e1-t1309-vulkan',
 [string]$Run = 'movie-validation-03',
 [string]$Evidence = 'V:\masseffect\me1-sw2\out\t1309',
 [int]$TimeoutSeconds = 604800
)
$ErrorActionPreference = 'Stop'
if ($Run -notmatch '^[a-zA-Z0-9_-]+$') { throw 'Invalid run name' }
$dest = Join-Path $Evidence ($Run + '-supervisor')
New-Item -ItemType Directory -Path $dest -ErrorAction Stop | Out-Null
function Save-Json($Name, $Value) {
 $target = Join-Path $dest $Name
 $Value | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath ($target + '.tmp') -Encoding UTF8
 Move-Item -LiteralPath ($target + '.tmp') -Destination $target -Force
}
$started = [DateTime]::UtcNow
Save-Json 'started.json' @{ pid=$PID; started=$started.ToString('o'); root=$Root; run=$Run; timeout=$TimeoutSeconds; script_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash }
$child = $null
try {
 $arguments = @('-d','Ubuntu','--','python3',"$Root/tests/t1309/run_validated.py","$Root/out/t1309/$Run",'--resources',"$Root/out/t1309/renderer721/resources.json",'--game','/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1','--timeout',"$TimeoutSeconds",'--stop-file',"$Root/out/t1309/$Run.stop")
 Save-Json 'command.json' $arguments
 $info = New-Object System.Diagnostics.ProcessStartInfo
 $info.FileName = 'wsl.exe'
 $info.Arguments = $arguments -join ' '
 $info.UseShellExecute = $false
 $info.CreateNoWindow = $true
 $info.RedirectStandardOutput = $true
 $info.RedirectStandardError = $true
 $child = New-Object System.Diagnostics.Process
 $child.StartInfo = $info
 if (-not $child.Start()) { throw 'WSL failed to start' }
 $stdout = [System.IO.File]::Create((Join-Path $dest 'runner.log'))
 $stderr = [System.IO.File]::Create((Join-Path $dest 'runner-stderr.log'))
 $outTask = $child.StandardOutput.BaseStream.CopyToAsync($stdout)
 $errTask = $child.StandardError.BaseStream.CopyToAsync($stderr)
 do {
  Save-Json 'heartbeat.json' @{ supervisor_pid=$PID; wsl_pid=$child.Id; utc=[DateTime]::UtcNow.ToString('o'); elapsed=([DateTime]::UtcNow-$started).TotalSeconds }
 } while (-not $child.WaitForExit(10000))
 $child.WaitForExit()
 $outTask.Wait(); $errTask.Wait(); $stdout.Dispose(); $stderr.Dispose()
 Save-Json 'result.json' @{ wsl_exit_code=$child.ExitCode; ended=[DateTime]::UtcNow.ToString('o'); elapsed=([DateTime]::UtcNow-$started).TotalSeconds; note='WSL status is separate from guest rc/signal in Linux result.json. An instance shutdown cannot preserve the guest wait status.' }
} catch {
 Save-Json 'error.json' @{ error=$_.ToString(); utc=[DateTime]::UtcNow.ToString('o') }
 throw
}
