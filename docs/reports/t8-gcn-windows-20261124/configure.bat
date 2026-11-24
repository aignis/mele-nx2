@echo off
setlocal
for %%V in (GCN_SOURCE GCN_OUT GCN_CMAKE GCN_NINJA GCN_CLANG GCN_CLANGXX GCN_VCVARS) do if not defined %%V (echo Missing environment variable %%V 1>&2 & exit /b 2)
call "%GCN_VCVARS%" >nul
if errorlevel 1 exit /b 1
if exist "%GCN_OUT%\no-spirv-cross" (echo GCN_OUT\no-spirv-cross must not exist 1>&2 & exit /b 2)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0verify-input.ps1" -Source "%GCN_SOURCE%" -Output "%GCN_OUT%"
if errorlevel 1 exit /b 1
"%GCN_CMAKE%" -S "%GCN_SOURCE%" -B "%GCN_OUT%" -G Ninja -DCMAKE_MAKE_PROGRAM="%GCN_NINJA%" -DCMAKE_C_COMPILER="%GCN_CLANG%" -DCMAKE_CXX_COMPILER="%GCN_CLANGXX%" -DCMAKE_BUILD_TYPE=Release -DGCN_BUILD_MSL=OFF -DGCN_BUILD_TOOLS=OFF -DGCN_SPIRV_CROSS_DIR="%GCN_OUT%\no-spirv-cross" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
exit /b %errorlevel%
