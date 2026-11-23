# Corte Linux: bloqueo reproducible antes de crear target

23-nov-2026. Se conserva la revisión
f952ac205b8b31f52e47c37a15e0b22b9558f2aa. Se creó un checkout independiente
en out/e3-f952-linux/source mediante clone --shared --no-checkout del repositorio
local f952 y checkout --detach de esa revisión. No se copiaron objetos Windows,
no se editaron el source/build de E2 ni sus archivos, ni se instaló software.
El object store alternativo apunta al repositorio local original: conservarlo
para reproducir este checkout; no constituye paquete autocontenido de fuentes.

## Resultado inmediato

Configuración Linux real con CMake 3.x y Ninja ya extraídos en
/tmp/me1-hos-tools/root/usr/bin. CMake necesita las bibliotecas ya presentes en
el mismo árbol; el script establece LD_LIBRARY_PATH exclusivamente para el
subproceso. No modifica configuración del sistema, loader global ni perfiles.
No se usó el CMake Windows para producir objetos Linux.

El configure termina con salida 1 en CMakeLists.txt:20, project(shadPS4):
No CMAKE_CXX_COMPILER could be found; No CMAKE_C_COMPILER could be found;
No CMAKE_ASM_COMPILER could be found. El PATH no contiene cc/gcc/clang ni
c++/g++/clang++. Los GCC localizados bajo /usr/bin y /opt/devkitpro son
cruzados ARM, no compiladores hosted Linux x86-64. Tampoco se localizaron
/usr/include/stdio.h, /usr/include/stdlib.h, crt1.o ni libc.so de desarrollo en
las rutas consultadas; libstdc++.so.6 runtime por sí sola no es un SDK C++23.
No se considera que esto excluya cualquier toolchain en otra ruta desconocida.

Evidencias locales conservadas:
out/e3-f952-linux/configure-v1/result.json, configure.stdout.log,
configure.stderr.log y build/CMakeFiles/CMakeConfigureLog.yaml.
El result incluye argumentos exactos, revisión y hashes de script, CMake,
Ninja y CMakeLists. El source estaba limpio al iniciar. Las dependencias y
submódulos de este nuevo checkout no se poblaron: todavía no se alcanzó su
resolución, así que no se afirma que el compilador sea el único requisito.

Reproducción desde WSL, usando un --out nuevo:

    python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-f952-images/scripts/configure_f952_linux.py --source /mnt/v/masseffect/me1-sw2/out/e3-f952-linux/source --cmake /tmp/me1-hos-tools/root/usr/bin/cmake --ninja /tmp/me1-hos-tools/root/usr/bin/ninja --tool-library-dir /tmp/me1-hos-tools/root/usr/lib/x86_64-linux-gnu --out /mnt/v/masseffect/me1-sw2/out/e3-f952-linux/configure-v2

## Sonda E2 y continuación condicionada

Se leyeron HANDOFF-E3.md y los logs linux-env-check, linux-vma-pie,
linux-vulkan-capabilities y linux-vulkan-native-map. Son evidencia de sondas
distintas: enumeración llvmpipe, anuncio de features y reserva mínima PIE.
No sustituyen el resultado final de creación del dispositivo f952 que E2
sigue preparando, ni acreditan la reserva del proceso del banco.
No se ejecutó ningún banco gráfico ni se utilizó una sonda como autorización
implícita para mapear el RT. No se repite la investigación del dispositivo.

Para continuar se necesita identificar un toolchain Linux x86-64 hosted C++23
ya disponible (compilador, ensamblador/linker, libc y biblioteca estándar de
desarrollo). La consigna actual prohíbe instalar/configurar el sistema.
Si no existe ese toolchain, el orquestador debe cambiar el entorno o el alcance;
no se reemplazará f952 por otro renderer o por objetos Windows.

Una vez resuelto: poblar cierre f952 en el árbol separado, portar inject.cmake
de E2 conservando dependencias reales, headless y shim FW_450 declarados;
revisar diferencias contra upstream y enlazar MemoryManager/AddressSpace,
Rasterizer y helper. El main diagnóstico Windows de E2 aún no se ha portado:
su uso de windows.h/VirtualQuery y su salida sin P0 no forman un banco Linux.
Después exigir la sonda final E2 y comprobar /proc/self/maps y VMA del proceso
real antes/después de MemoryManager/renderer; mapear RT+CMASK agrupados sin
desplazamiento. Solo entonces implementar/ejecutar P0→N1→P1 con una TextureCache,
readback lineal, PNG y comparación. El detalle del relevo permanece en
f952-image-next-cut.md. Nada de ello está acreditado por este configure fallido.

No hay target creado/enlazado, helper ejecutado, PNG ni diferencias de píxeles.
La integración ejecutable y la prueba visual quedan pendientes, no completadas.
