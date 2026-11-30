param([Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Output) { throw 'Output must be a new directory' }
$null = New-Item -ItemType Directory -Path $Output
$Output = (Resolve-Path -LiteralPath $Output).Path
$gpu = & nvidia-smi --query-gpu=name,driver_version,pci.device_id --format=csv
$gpu | Set-Content -LiteralPath (Join-Path $Output 'gpu.txt')
$sdk = Get-ChildItem C:/VulkanSDK -Directory | Sort-Object Name -Descending | Select-Object -First 1
$manifest = Join-Path $sdk.FullName 'Bin/VkLayer_khronos_validation.json'
$layer = Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
if ($layer.layer.name -ne 'VK_LAYER_KHRONOS_validation') { throw 'Wrong layer manifest' }
# Process-local settings only. This query creates no game device or submissions.
'khronos_validation.validate_sync = true' | Set-Content -Encoding ascii -LiteralPath (Join-Path $Output 'vk_layer_settings.txt')
$keys = 'VK_LAYER_PATH','VK_INSTANCE_LAYERS','VK_LAYER_SETTINGS_PATH','VK_LOADER_DEBUG'
$old = @{}
foreach ($key in $keys) { $old[$key] = [Environment]::GetEnvironmentVariable($key, 'Process') }
try {
    $env:VK_LAYER_PATH = Split-Path $manifest
    $env:VK_INSTANCE_LAYERS = 'VK_LAYER_KHRONOS_validation'
    $env:VK_LAYER_SETTINGS_PATH = $Output
    $env:VK_LOADER_DEBUG = 'layer'
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = (Get-Command vulkaninfo.exe).Source
    $psi.Arguments = '--summary'
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $proc = New-Object System.Diagnostics.Process
    $proc.StartInfo = $psi
    $null = $proc.Start()
    $stdout = $proc.StandardOutput.ReadToEndAsync()
    $stderr = $proc.StandardError.ReadToEndAsync()
    if (-not $proc.WaitForExit(20000)) { $proc.Kill(); throw 'Vulkan summary timeout 20 seconds' }
    $stdout.Result | Set-Content -LiteralPath (Join-Path $Output 'sync-summary.txt')
    $stderr.Result | Set-Content -LiteralPath (Join-Path $Output 'sync-loader.txt')
    $exitCode = $proc.ExitCode
} finally {
    foreach ($key in $keys) { [Environment]::SetEnvironmentVariable($key, $old[$key], 'Process') }
}
$roots = @('C:/Program Files/NVIDIA Corporation', 'C:/Program Files/NVIDIA Nsight Graphics', 'C:/NVIDIA', 'C:/Program Files/Epic Games/UE_5.8/Engine/Source/ThirdParty/NVIDIA/NVaftermath', 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/ThirdParty/NVIDIA/NVaftermath')
$found = @(foreach ($root in $roots) {
    if (Test-Path -LiteralPath $root) {
        Get-ChildItem -LiteralPath $root -Filter '*Aftermath*' -Recurse -File -Depth 5 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
    }
})
$record = [ordered]@{
    task = 'T590 (banco Vulkan real)'; utc = [DateTime]::UtcNow.ToString('o')
    gpu = $gpu; layer_manifest = $manifest; layer_manifest_sha256 = (Get-FileHash $manifest).Hash
    sync_query_rc = $exitCode; synchronization_setting = 'khronos_validation.validate_sync = true'
    khronos_loader_insertion_seen = ($stderr.Result -match 'Insert instance layer.*VK_LAYER_KHRONOS_validation')
    game_run = $false; movie_opened = $false; movie_end = $false; crash_reproduced = $false
    game_gpu_result = $null; shader_id = $null; shader_address = $null
    aftermath_candidates = $found; aftermath_hashes = @(foreach ($file in $found) { [ordered]@{path=$file; sha256=(Get-FileHash -LiteralPath $file).Hash} }); aftermath_search_roots = $roots; aftermath_search_depth = 5
    aftermath_enabled = $false; aftermath_runtime_dll_found = @($found | Where-Object { $_ -match '\.dll$' }).Count -gt 0
    compatibility = 'RTX 2080 Ti is Turing; driver 610.88 exceeds documented Vulkan Windows R445 minimum. Capability only; SDK integration untested.'
    source = 'https://docs.nvidia.com/nsight-aftermath/SDK/index.html'
    scope = 'Windows instance query with synchronization settings; no command buffer or game validation, no installations'
}
$record | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $Output 'windows-gate.json')
$record | ConvertTo-Json -Depth 6
if ($exitCode -ne 0) { exit 2 }
