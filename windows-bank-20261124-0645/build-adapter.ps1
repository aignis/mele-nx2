param([string]$GcnRoot,[string]$GcnLib,[string]$Source='run_micro.cpp',[string]$Exe='run_micro.exe',[switch]$WithDetiler)
$ErrorActionPreference='Continue'
$root=$PSScriptRoot
$clang='C:\Program Files\LLVM\bin\clang++.exe'
$sdk='C:\VulkanSDK\1.4.363.0'
$kit='C:\Program Files (x86)\Windows Kits\10\Lib\10.0.26100.0\um\x64'
$argsForClang=@('-std=c++23','-O2','-ffunction-sections','-fdata-sections','-fms-runtime-lib=dll','-D_CRT_SECURE_NO_WARNINGS','-DFMT_USE_NONTYPE_TEMPLATE_ARGS=0','-I',"$GcnRoot\include",'-I',"$sdk\Include",(Join-Path $root $Source),$GcnLib,"$sdk\Lib\vulkan-1.lib","$kit\User32.Lib","$kit\Gdi32.Lib",'-o',(Join-Path $root $Exe))
if($WithDetiler){$argsForClang+=@('-I',"$GcnRoot\src",'-I',"$GcnRoot\externals\fmt\include",'-I',"$GcnRoot\externals\magic_enum\include",'-I',"$GcnRoot\externals\boost",'-I',"$root\renderer\replay\shadps4",'-I',"$root\renderer\replay\shadps4\common","$root\renderer\replay\shadps4_tiling.cpp","$root\renderer\replay\shadps4\video_core\amdgpu\tiling.cpp","$root\renderer\replay\shadps4\common\number_utils.cpp")}
$argsForClang+=@("$root\renderer\replay\shadps4_formats.cpp","$root\renderer\replay\shadps4_rt.cpp","$root\renderer\replay\shadps4\video_core\renderer_vulkan\liverpool_to_vk.cpp")
$argsForClang | ConvertTo-Json | Set-Content (Join-Path $root "$Exe.build-args.json")
& $clang @argsForClang 2>&1 | Tee-Object (Join-Path $root "$Exe.build.log")
if($LASTEXITCODE -ne 0){throw "Build failed $LASTEXITCODE"}



