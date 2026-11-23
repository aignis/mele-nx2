@echo off
call "C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\Tools\VsDevCmd.bat" -no_logo -arch=x64 -host_arch=x64
if errorlevel 1 exit /b %errorlevel%
"V:\masseffect\me1-sw2\out\e3-fastclear-cmake\tools\cmake\data\bin\cmake.exe" --build "V:\masseffect\me1-sw2\out\e3-fastclear-cmake\build" --target e2_fastclear_visual --parallel 4 >V:\masseffect\me1-sw2\out\e2-fastclear\cmake-target\build-vma-diagnostic.log 2>&1
set "e2_result=%errorlevel%"
>V:\masseffect\me1-sw2\out\e2-fastclear\cmake-target\build-vma-diagnostic-exit.txt echo %e2_result%
exit /b %e2_result%
