param(
    [string]$GcnRoot = 'C:\Users\halco\e2-gcn-windows-20261124\source',
    [string]$GcnLib  = 'C:\Users\halco\e2-gcn-windows-20261124\build\gcn_recompiler.lib',
    [string]$BankRef = 'V:\masseffect\me1-sw2\out\e3-windows-bank-20261124-0645'
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$clang = 'C:\Program Files\LLVM\bin\clang++.exe'
$sdk = 'C:\VulkanSDK\1.4.363.0'
$kit = 'C:\Program Files (x86)\Windows Kits\10\Lib\10.0.26100.0\um\x64'

# 1. Build bank_f952_d00.exe
$bankArgs = @(
    '-std=c++23','-O2','-ffunction-sections','-fdata-sections','-fms-runtime-lib=dll',
    '-D_CRT_SECURE_NO_WARNINGS','-DFMT_USE_NONTYPE_TEMPLATE_ARGS=0',
    '-I',"$GcnRoot\include",
    '-I',"$sdk\Include",
    '-I',"$GcnRoot\src",
    '-I',"$GcnRoot\externals\fmt\include",
    '-I',"$GcnRoot\externals\magic_enum\include",
    '-I',"$GcnRoot\externals\boost",
    '-I',"$BankRef\renderer\replay\shadps4",
    '-I',"$BankRef\renderer\replay\shadps4\common",
    (Join-Path $root 'bank_f952_d00.cpp'),
    $GcnLib,
    "$sdk\Lib\vulkan-1.lib",
    "$kit\User32.Lib",
    "$kit\Gdi32.Lib",
    "$BankRef\renderer\replay\shadps4_tiling.cpp",
    "$BankRef\renderer\replay\shadps4\video_core\amdgpu\tiling.cpp",
    "$BankRef\renderer\replay\shadps4\common\number_utils.cpp",
    "$BankRef\renderer\replay\shadps4_formats.cpp",
    "$BankRef\renderer\replay\shadps4_rt.cpp",
    "$BankRef\renderer\replay\shadps4\video_core\renderer_vulkan\liverpool_to_vk.cpp",
    '-o',(Join-Path $root 'bank_f952_d00.exe')
)
$bankArgs | ConvertTo-Json | Set-Content (Join-Path $root 'bank_f952_d00.exe.build-args.json')
$ErrorActionPreference = 'Continue'
& $clang @bankArgs 2>&1 | Tee-Object (Join-Path $root 'bank_f952_d00.exe.build.log')
if ($LASTEXITCODE -ne 0) { throw "bank_f952_d00 build failed: $LASTEXITCODE" }

# 2. Build standalone unit/negative test binary test_f952_loader.exe
$testArgs = @(
    '-std=c++23','-O2','-Wall','-Wextra','-fms-runtime-lib=dll',
    '-I',"$sdk\Include",
    (Join-Path $root 'test_f952_loader.cpp'),
    '-o',(Join-Path $root 'test_f952_loader.exe')
)
$testArgs | ConvertTo-Json | Set-Content (Join-Path $root 'test_f952_loader.exe.build-args.json')
& $clang @testArgs 2>&1 | Tee-Object (Join-Path $root 'test_f952_loader.exe.build.log')
if ($LASTEXITCODE -ne 0) { throw "test_f952_loader build failed: $LASTEXITCODE" }
Write-Output "BUILD_ALL_OK"
