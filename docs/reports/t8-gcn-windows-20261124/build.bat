@echo off
setlocal
for %%V in (GCN_SOURCE GCN_OUT GCN_CMAKE GCN_NINJA GCN_CLANG GCN_CLANGXX GCN_VCVARS) do if not defined %%V (echo Missing environment variable %%V 1>&2 & exit /b 2)
call "%GCN_VCVARS%" >nul
if errorlevel 1 exit /b 1
"%GCN_CMAKE%" --build "%GCN_OUT%" --target gcn_recompiler --parallel 4
exit /b %errorlevel%
