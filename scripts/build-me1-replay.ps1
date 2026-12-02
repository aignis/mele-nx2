param(
    [string]$Clang = 'C:\Program Files\LLVM\bin\clang++.exe',
    [string]$GcnRoot = '',
    [string]$GcnLib = '',
    [string]$VulkanSdk = 'C:\VulkanSDK\1.4.363.0'
)

# Native glslang/clang diagnostics are emitted on stderr even for successful
# builds. Keep explicit path/exit-code checks below as the failure gate.
$ErrorActionPreference = 'Continue'
$root = Resolve-Path (Join-Path $PSScriptRoot '..')
$src = Join-Path $root 'renderer\replay\me1_replay.cpp'
$quadVert = Join-Path $root 'renderer\replay\me1_quad.vert'
$outDir = Join-Path $root 'out\me1-replay'
$exe = Join-Path $outDir 'me1_replay.exe'
$quadSpv = Join-Path $outDir 'me1_quad.vert.spv'
# Default to the vendored shadPS4 GCN recompiler source and its fixed library
# (the fix adds SpvCapabilityGroupNonUniformVote, required by the CS shaders).
# Override with -GcnRoot / -GcnLib for an external build.
if ($GcnRoot -eq '') { $GcnRoot = Join-Path $root 'third_party\shadps4_shader' }
$gcnInclude = Join-Path $GcnRoot 'include'
if ($GcnLib -eq '') { $GcnLib = Join-Path $root 'out\shadps4_shader-build\gcn_recompiler.lib' }
$gcnLibrary = $GcnLib
$vulkanInclude = Join-Path $VulkanSdk 'Include'
$vulkanLibrary = Join-Path $VulkanSdk 'Lib\vulkan-1.lib'
$windowsKitLib = 'C:\Program Files (x86)\Windows Kits\10\Lib\10.0.26100.0\um\x64'
$user32Library = Join-Path $windowsKitLib 'User32.Lib'
$gdi32Library = Join-Path $windowsKitLib 'Gdi32.Lib'

foreach ($path in @($Clang, $gcnInclude, $gcnLibrary, $vulkanInclude, $vulkanLibrary,
                    $user32Library, $gdi32Library)) {
    if (-not (Test-Path $path)) { throw "No se encuentra: $path" }
}
if (-not (Test-Path $quadVert)) { throw "No se encuentra: $quadVert" }
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
& (Join-Path $VulkanSdk 'Bin\glslangValidator.exe') -V $quadVert -o $quadSpv 2>&1 | Out-Host
if ($LASTEXITCODE -ne 0) { throw "compilación del VS host fallida ($LASTEXITCODE)" }
& $Clang -std=c++17 -O2 -Wall -Wextra -Wpedantic -fms-runtime-lib=dll -D_CRT_SECURE_NO_WARNINGS `
    -I $gcnInclude -I $vulkanInclude $src $gcnLibrary $vulkanLibrary $user32Library $gdi32Library -o $exe 2>&1 | Out-Host
if ($LASTEXITCODE -ne 0) { throw "build de me1_replay fallido ($LASTEXITCODE)" }

Write-Host "listo: $exe"
