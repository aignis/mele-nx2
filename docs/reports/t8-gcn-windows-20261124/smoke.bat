@echo off
setlocal
for %%V in (GCN_SOURCE GCN_OUT GCN_CMAKE GCN_NINJA GCN_CLANG GCN_CLANGXX GCN_VCVARS) do if not defined %%V (echo Missing environment variable %%V 1>&2 & exit /b 2)
call "%GCN_VCVARS%" >nul
if errorlevel 1 exit /b 1
"%GCN_CLANG%" -O2 -I"%GCN_SOURCE%\include" -c "%~dp0smoke.c" -o "%GCN_OUT%\smoke.obj"
if errorlevel 1 exit /b 1
"%GCN_CLANGXX%" "%GCN_OUT%\smoke.obj" "%GCN_OUT%\gcn_recompiler.lib" -o "%GCN_OUT%\smoke.exe"
if errorlevel 1 exit /b 1
"%GCN_OUT%\smoke.exe"
exit /b %errorlevel%
