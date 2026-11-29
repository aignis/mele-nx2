param([switch]$Execute)
$ErrorActionPreference = 'Stop'
$thorArgs = @('-d', 'Ubuntu', '--', 'python3', '/home/icasula/e2-t897-equivalence/tests/t937/thor.py')
if ($Execute) { $thorArgs += '--execute' }
& wsl @thorArgs
if ($LASTEXITCODE -ne 0) { throw "Thor preparation/execution failed ($LASTEXITCODE)" }
