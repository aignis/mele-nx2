# Contraste clang Windows → C++ Linux

Se revisó LINUX-DEVICE-PREFLIGHT.md de E2 y se mantuvo intacto el configure
fallido de out/e3-f952-linux/configure-v1. Ninguna instalación, traslado ni
configuración del sistema. La prueba no utiliza Vulkan ni ejecuta f952.

Resultado reproducible en out/e3-f952-linux/cpp-toolchain-v1/result.json:

- clang++ Windows 23.1.5 acepta --target=x86_64-linux-gnu -std=c++23 y compila
  un TU con `if consteval` y static_assert. El frontend C++23 está disponible.
- GNU as/ld 2.42 de WSL ensamblan un arranque mínimo propio y enlazan ELF64
  x86-64 PIE. El arranque incluye .note.GNU-stack, sin pila ejecutable solicitada.
- Un TU sin headers que usa new int/delete enlaza con las bibliotecas runtime
  existentes libstdc++.so.6, libgcc_s.so.1 y libc.so.6. Ejecutado en WSL: salida 0.
  readelf confirma DYN/x86-64 y conserva las dependencias dinámicas.
- Los tres TU independientes que incluyen vector, span o expected fallan,
  cada uno con salida 1 y `file not found`. Son fallos de disponibilidad de
  headers/rutas, no rechazos de esos componentes por semántica C++23.

El verbose del driver Windows muestra únicamente su directorio resource de
Clang como include existente; /usr/include, /include y /usr/local/include se
interpretan desde Windows y no existen allí. El driver no obtiene un sysroot
Linux automáticamente de WSL. En las rutas WSL consultadas tampoco se encontró
un conjunto hosted x86-64 en /usr/include/c++ o /usr/lib/gcc/x86_64-linux-gnu.
Los árboles C++ encontrados bajo /tmp/me1-movie-arch-toolchain y devkitpro
son ARM; no se consideran headers de plataforma x86-64 intercambiables.
La búsqueda es acotada: no demuestra inexistencia en cualquier ruta del equipo.

Esto precisa el diagnóstico anterior: CMake no descubre compiladores nativos
en PATH, pero sí existe un frontend Windows capaz de emitir ELF Linux y un
enlazador WSL usable. El bloqueo actual acreditado es la falta de un cierre
hosted Linux x86-64 de headers y desarrollo accesible al driver. libstdc++
runtime no aporta por sí sola esos headers. El startup manual tampoco valida
CRT general, inicialización estática, TLS, destructores, unwinding ni CMake
invocando herramientas en dos sistemas. No se ha probado libstdc++ C++23
completa ni se deduce incompatibilidad de ABI del runtime observado.

f952 incluye vector/span y otros componentes de biblioteca estándar. No basta
con que el probe C o este programa sin headers enlacen. Para avanzar sin
instalar hay que localizar un sysroot hosted Linux x86-64 ya disponible con
headers C/C++, partes específicas de plataforma, CRT y desarrollo compatibles,
y exponer sus rutas al driver de manera explícita y documentada. No reutilizar
headers MSVC o ARM ni introducir stubs como sustituto de la biblioteca estándar.
Después se deberá probar el TU real y el cierre CMake; no están acreditados.

Reproducción desde Windows, con directorio de salida nuevo:

    python scripts/audit_linux_cpp_toolchain.py --clang "C:/Program Files/LLVM/bin/clang++.exe" --out V:/masseffect/me1-sw2/out/e3-f952-linux/cpp-toolchain-v2

El script conserva comandos, salidas, códigos y hashes de todos los artefactos
y del compilador. Solo fuentes del audit y documentación se publican. Objetos,
ELF y logs quedan locales. El target de imagen continúa sin configurar/enlazar;
P0/N1/P1, PNG y comparación de píxeles siguen pendientes.
