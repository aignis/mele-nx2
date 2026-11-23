@echo off
call "C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\Tools\VsDevCmd.bat" -no_logo -arch=x64 -host_arch=x64
if errorlevel 1 exit /b %errorlevel%
"V:\masseffect\me1-sw2\out\e3-fastclear-cmake\tools\cmake\data\bin\cmake.exe" -S "V:\masseffect\me1-sw2\out\e3-fastclear-cmake\source" -B "V:\masseffect\me1-sw2\out\e3-fastclear-cmake\build" -DHAVE_ENDIAN_H:INTERNAL= -DCMAKE_PROJECT_INCLUDE=V:/masseffect/me1-sw2/out/e2-fastclear/cmake-target/inject.cmake >V:\masseffect\me1-sw2\out\e2-fastclear\cmake-target\configure.log 2>&1
exit /b %errorlevel%
