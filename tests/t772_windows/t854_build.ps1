param([ValidateSet('Configure','Build')][string]$Action='Build',[string[]]$Targets=@('shadps4'))
$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
foreach($line in (& cmd.exe /d /c (Join-Path $PSScriptRoot 'env.cmd'))){
 if($line -match '^([^=]+)=(.*)$'){[Environment]::SetEnvironmentVariable($matches[1],$matches[2],'Process')}
}
$cmake='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe'
$root=$root.Replace('\','/'); $out=Join-Path $root 'out/t854'; $out=$out.Replace('\','/')
$ErrorActionPreference='Continue'
if($Action -eq 'Configure'){
 & $cmake -S "$root/out/t772/upstream" -B "$out/build-top" -G Ninja '-DCMAKE_MAKE_PROGRAM=C:/Users/halco/miniconda3/Scripts/ninja.exe' '-DCMAKE_C_COMPILER=C:/Program Files/LLVM/bin/clang-cl.exe' '-DCMAKE_CXX_COMPILER=C:/Program Files/LLVM/bin/clang-cl.exe' -DCMAKE_BUILD_TYPE=Release "-DME1_T772_HARNESS=$out/harness" "-DME1_T772_ROOT=$root" "-DCMAKE_PROJECT_TOP_LEVEL_INCLUDES=$out/pc_arena.cmake" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DME1_PC_GUEST_ARENA=ON -DENABLE_DISCORD_RPC=OFF -DENABLE_UPDATER=OFF -DHAVE_ENDIAN_H=OFF *> "$out/configure-top.log"
 $rc=$LASTEXITCODE;Get-Content "$out/configure-top.log" -Tail 20;exit $rc
}
& $cmake --build "$out/build-top" --target $Targets --parallel 4 *> "$out/build-top.log"
$rc=$LASTEXITCODE;Get-Content "$out/build-top.log" -Tail 25;exit $rc
