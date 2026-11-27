param([Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference = 'Stop'
$tool = (Get-Command vulkaninfo.exe -ErrorAction Stop).Source
New-Item -ItemType Directory -Force -Path $Output | Out-Null
$Output = (Resolve-Path -LiteralPath $Output).Path
$results = @()
# Full enumeration is captured from an attached console; hidden full queries timed out.
foreach ($mode in @('summary')) {
    $stdout = Join-Path $Output ("vulkan-$mode.txt")
    $stderr = Join-Path $Output ("vulkan-$mode-stderr.txt")
    $startInfo = New-Object System.Diagnostics.ProcessStartInfo
    $startInfo.FileName = $tool
    if ($mode -eq 'summary') { $startInfo.Arguments = '--summary' }
    $startInfo.UseShellExecute = $false
    $startInfo.CreateNoWindow = $true
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true
    $startInfo.RedirectStandardInput = $true
    $query = New-Object System.Diagnostics.Process
    $query.StartInfo = $startInfo
    try {
        [void]$query.Start()
        $query.StandardInput.Close()
        $outputTask = $query.StandardOutput.ReadToEndAsync()
        $errorTask = $query.StandardError.ReadToEndAsync()
        if (!$query.WaitForExit(20000)) {
            $query.Kill()
            $query.WaitForExit()
            throw "vulkaninfo $mode timed out after 20 seconds"
        }
        $toolExitCode = $query.ExitCode
        $outputTask.Result | Set-Content -Encoding UTF8 -LiteralPath $stdout
        $errorTask.Result | Set-Content -Encoding UTF8 -LiteralPath $stderr
    } finally { $query.Dispose() }
    $results += [ordered]@{mode=$mode; exit_code=$toolExitCode; stdout_sha256=(Get-FileHash -LiteralPath $stdout -Algorithm SHA256).Hash; stderr_sha256=(Get-FileHash -LiteralPath $stderr -Algorithm SHA256).Hash}
    if ($toolExitCode -ne 0) { throw "vulkaninfo $mode failed: $toolExitCode; see $stderr" }
}
[ordered]@{
    tool=$tool
    tool_sha256=(Get-FileHash -LiteralPath $tool -Algorithm SHA256).Hash
    utc=(Get-Date).ToUniversalTime().ToString('o')
    scope='Actual Windows Vulkan summary enumeration only; detailed properties require console vulkaninfo; no allocation/import or rendering test'
    results=$results
} | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $Output 'windows-query.json')
Write-Output "Windows Vulkan enumeration saved to $Output"
