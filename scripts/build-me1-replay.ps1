param(
    [string]$Clang = 'C:\Program Files\LLVM\bin\clang++.exe',
    [string]$GcnRoot = 'C:\src\PS4Recomp\3rdparty\gcn-recompiler',
    [string]$VulkanSdk = 'C:\VulkanSDK\1.4.363.0'
)

$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..')
$src = Join-Path $root 'renderer\replay\me1_replay.cpp'
$outDir = Join-Path $root 'out\me1-replay'
$exe = Join-Path $outDir 'me1_replay.exe'
$gcnInclude = Join-Path $GcnRoot 'include'
$gcnLibrary = Join-Path $GcnRoot 'build-me1\gcn_recompiler.lib'
$vulkanInclude = Join-Path $VulkanSdk 'Include'
$vulkanLibrary = Join-Path $VulkanSdk 'Lib\vulkan-1.lib'

foreach ($path in @($Clang, $gcnInclude, $gcnLibrary, $vulkanInclude, $vulkanLibrary)) {
    if (-not (Test-Path $path)) { throw "No se encuentra: $path" }
}
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
& $Clang -std=c++17 -O2 -Wall -Wextra -Wpedantic -fms-runtime-lib=dll -D_CRT_SECURE_NO_WARNINGS `
    -I $gcnInclude -I $vulkanInclude $src $gcnLibrary $vulkanLibrary -o $exe
if ($LASTEXITCODE -ne 0) { throw "build de me1_replay fallido ($LASTEXITCODE)" }

Write-Host "listo: $exe"
