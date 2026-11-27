param([Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference = 'Stop'
$tool = (Get-Command vulkaninfo.exe -ErrorAction Stop).Source
New-Item -ItemType Directory -Force -Path $Output | Out-Null
$Output = (Resolve-Path -LiteralPath $Output).Path
$results = @()
foreach ($mode in @('summary', 'full')) {
    $stdout = Join-Path $Output ("vulkan-$mode.txt")
    $stderr = Join-Path $Output ("vulkan-$mode-stderr.txt")
    $queryProcess = @{FilePath=$tool; WindowStyle='Hidden'; Wait=$true; PassThru=$true; RedirectStandardOutput=$stdout; RedirectStandardError=$stderr}
    if ($mode -eq 'summary') { $queryProcess.ArgumentList = '--summary' }
    $completedQuery = Start-Process @queryProcess
    $toolExitCode = $completedQuery.ExitCode
    $results += [ordered]@{mode=$mode; exit_code=$toolExitCode; stdout_sha256=(Get-FileHash -LiteralPath $stdout -Algorithm SHA256).Hash; stderr_sha256=(Get-FileHash -LiteralPath $stderr -Algorithm SHA256).Hash}
    if ($toolExitCode -ne 0) { throw "vulkaninfo $mode failed: $toolExitCode; see $stderr" }
}
[ordered]@{
    tool=$tool
    tool_sha256=(Get-FileHash -LiteralPath $tool -Algorithm SHA256).Hash
    utc=(Get-Date).ToUniversalTime().ToString('o')
    scope='Actual Vulkan property/feature enumeration on Windows; no allocation/import or game rendering test'
    results=$results
} | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $Output 'windows-query.json')
Write-Output "Windows Vulkan enumeration saved to $Output"
