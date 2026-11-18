param(
    [string]$Clang = 'C:\Program Files\LLVM\bin\clang++.exe',
    [string]$GcnRoot = 'C:\src\PS4Recomp\3rdparty\gcn-recompiler',
    [string]$VulkanSdk = 'C:\VulkanSDK\1.4.363.0'
)

$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..')
$src = Join-Path $root 'renderer\replay\me1_replay.cpp'
$quadVert = Join-Path $root 'renderer\replay\me1_quad.vert'
$outDir = Join-Path $root 'out\me1-replay'
$exe = Join-Path $outDir 'me1_replay.exe'
$quadSpv = Join-Path $outDir 'me1_quad.vert.spv'
$gcnInclude = Join-Path $GcnRoot 'include'
$gcnLibrary = Join-Path $GcnRoot 'build-me1\gcn_recompiler.lib'
$vulkanInclude = Join-Path $VulkanSdk 'Include'
$vulkanLibrary = Join-Path $VulkanSdk 'Lib\vulkan-1.lib'

foreach ($path in @($Clang, $gcnInclude, $gcnLibrary, $vulkanInclude, $vulkanLibrary)) {
    if (-not (Test-Path $path)) { throw "No se encuentra: $path" }
}
if (-not (Test-Path $quadVert)) { throw "No se encuentra: $quadVert" }
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
& (Join-Path $VulkanSdk 'Bin\glslangValidator.exe') -V $quadVert -o $quadSpv
if ($LASTEXITCODE -ne 0) { throw "compilación del VS host fallida ($LASTEXITCODE)" }
& $Clang -std=c++17 -O2 -Wall -Wextra -Wpedantic -fms-runtime-lib=dll -D_CRT_SECURE_NO_WARNINGS `
    -I $gcnInclude -I $vulkanInclude $src $gcnLibrary $vulkanLibrary -o $exe
if ($LASTEXITCODE -ne 0) { throw "build de me1_replay fallido ($LASTEXITCODE)" }

Write-Host "listo: $exe"
