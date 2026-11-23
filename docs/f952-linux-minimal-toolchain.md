# Toolchain mínimo autorizado en Ubuntu WSL

La simulación autorizada se repitió el 23-nov-2026 mediante:

    apt-get -s install g++-13 libc6-dev cmake ninja-build

Salida 0: 0 upgraded, 42 newly installed, 0 to remove, 96 not upgraded.
Las 42 líneas Inst (nombres y versiones) coinciden exactamente con
out/inv-f952-apt-simulation/base-simulation.txt. comparison.json conserva ambos
listados. No se actualizaron índices ni se instaló el conjunto ampliado de CI.

Se ejecutó el mismo install sin -y, confirmando Y. sudo -n no pudo autenticar;
el intento salió 1 sin instalar. Se ejecutó después como root mediante WSL,
con la misma lista aprobada, sin cambiar configuración de sudo ni credenciales.
APT volvió a anunciar 0/42/0, 82,6 MB de descarga y 285 MB adicionales, y terminó
con salida 0. dpkg-query --status acredita los 42 como install ok installed.
La primera consulta de formato dpkg produjo campos vacíos por el paso de
argumentos Windows/WSL; se conserva y no se utiliza como evidencia de estado.

Logs y manifiestos locales, sin paquetes publicados:
out/e3-f952-linux/apt-minimal/{comparison.json,install-root-result.json,
install-root.stdout.log,install-root.stderr.log,installed-packages-status.log,
evidence-manifest-v2.json}. No se borraron ni actualizaron paquetes existentes
según el plan y el resumen de la operación; no se afirma una auditoría global
de todos los efectos de los scripts de mantenimiento de los paquetes.

## Verificación hosted

g++-13 13.3.0 compila con -std=c++23 y ejecuta un programa que combina
std::expected, std::span y std::format; el texto esperado coincide y la salida
es 0. CMake instalado: 3.28.3; Ninja: 1.11.1. Evidencia reproducible:
out/e3-f952-linux/hosted-cpp23-v2/result.json.

    python3 scripts/verify_hosted_cpp23.py --cxx g++-13 --out /ruta/nueva

Este resultado resuelve el gate de toolchain mínimo de los informes previos;
no implica que todo C++23, todos los TU f952 o sus dependencias compilen.

## Configure retomado

Se mantiene f952ac205b8b31f52e47c37a15e0b22b9558f2aa en
out/e3-f952-linux/source y un build nuevo configure-native-v1/build. Se usan
CC=gcc-13 y CXX=g++-13 explícitos; el script registra esas variables. El
configure anterior sin compiladores permanece intacto en configure-v1.

Los archivos fuente de dependencias proceden del árbol local f952 ya fijado,
no de objetos Windows. La copia final recorre fuentes omitiendo tests/docs,
ejemplos y binarios; excluye mesa-kosmickrisp/vulkan-loader, usados por el caso
Apple del upstream. Los intentos de inventario recursivo completo fueron
interrumpidos por su coste; puede haber documentos adicionales ya copiados.
source-copy-scope.json delimita la copia, no certifica una compilación completa.
Si CMake necesita algún archivo omitido se recuperará del original, sin stubs.
El original de E2 no se modifica.

Para conservar la identidad FFmpeg de CMake se copió metadata de un clon local
--shared --no-checkout de su submódulo, fijado en 94dde08. El object store del
checkout raíz y esa metadata usan alternates POSIX hacia el repositorio local
original; conservarlo. Esto no es un paquete autocontenido. Los artefactos de
FFmpeg Linux que obtiene la receta upstream quedan en el build local, sin
mezclarlos con los prebuilt Windows ni publicarlos en el proyecto.

Comando (rutas WSL):

    env CC=gcc-13 CXX=g++-13 python3 scripts/configure_f952_linux.py --source /mnt/v/masseffect/me1-sw2/out/e3-f952-linux/source --cmake /usr/bin/cmake --ninja /usr/bin/ninja --tool-library-dir /usr/lib/x86_64-linux-gnu --out /mnt/v/masseffect/me1-sw2/out/e3-f952-linux/configure-native-v1

El comando ya se ejecutó: usar otro --out para repetirlo. La salida y resultado
terminal se guardan allí. No se invoca ejecución gráfica como parte del script.
Antes del banco siguen siendo obligatorios sonda final E2, mapa comprobado en
el proceso real e integración del target headless. Un configure o build exitoso
no sustituye P0/N1/P1, PNG ni comparación de píxeles.

## Target separado y estado del build

configure-native-v1 terminó con salida 1 por ausencia de X11/Wayland en SDL.
Se conserva ese resultado y una copia del CMakeConfigureLog de ese punto.
La opción documentada de SDL_UNIX_CONSOLE_BUILD=ON permitió terminar
configure-native-v2 con salida 0, sin instalar dependencias de escritorio.
stderr v2 conserva dos errores auxiliares al crear symlinks libpng en NTFS:
no se ocultan ni se interpretan como validación limpia.

Se cambió únicamente el CMake de libpng de la copia privada: sus dos llamadas
`cmake -E create_symlink` pasan a `copy_if_different`. No cambian fuentes C ni
formato de imagen. bank/libpng-copy-links.patch y adaptations.json conservan
el diff e identidad de los archivos. configure-native-v3 incorpora esta
adaptación y el hook scripts/f952_linux_target.cmake: salida 0, sin los errores
de symlinks. Permanecen warnings ALSA no disponible y opción OpenAL obsoleta;
no se reclama audio ni ventana.

e3_f952_linux_mapping hereda todos los sources y dependencias del shadps4 f952
excepto main y la sustitución headless de Instance documentada por E2. Usa
copias privadas byte a byte de ese headless y su shim completo FW450. Su main
Linux nuevo conserva MemoryManager/AddressSpace, PageManager y renderer reales,
agrupa RT+CMASK en 8 MiB y mapea EOP/decoy aparte antes de construir Liverpool.
El helper queda compilado mediante referencia de función. El programa pide un
token de revisión E2 y comprueba /proc/self/maps en el propio proceso, pero el
token no sustituye la revisión externa de la sonda ni prueba que esta sea válida.
No se ha ejecutado.

El main solo prepara el gate de mapa/construcción: escribe sus comprobaciones
de alias en CMASK y mapas auxiliares, no inicializa RT desde CPU. Aún no prueba
padding extremo, Protect, negativos de solape ni imágenes. Termina con salida 2
incluso si completa esa etapa, para que no pueda clasificarse como PASS visual.
P0/N1/P1 y readback ejecutado todavía no están implementados en este main.

Build iniciado con cuatro procesos, logs streaming en
out/e3-f952-linux/build-mapping-v1/build.log; result.json se escribe al terminar:

    python3 scripts/build_f952_linux.py --source /mnt/v/masseffect/me1-sw2/out/e3-f952-linux/source --build /mnt/v/masseffect/me1-sw2/out/e3-f952-linux/configure-native-v1/build --out /mnt/v/masseffect/me1-sw2/out/e3-f952-linux/build-mapping-v1 --parallel 4

El script solo construye y registra identidad; nunca ejecuta el resultado.
El estado terminal del build debe consultarse en result.json, no inferirse de
este checkpoint. El hook requiere E3_BANK_ROOT, E3_HEADLESS_INSTANCE y
E3_FW450_INCLUDE, con rutas exactas registradas en configure-native-v3/result.json.
No se ha solicitado ni instalado ningún paquete adicional a los 42 aprobados.

## Primer fallo del build y reanudación

build-mapping-v1 terminó con salida 1 tras unas 515 acciones del plan de 2336:
libpng no pudo generar pnglibconf.tf7 (`options.awk: bad line (11): com`). Sus
entradas copiadas del checkout Windows tenían CRLF. Se normalizaron a LF solo
scripts/pnglibconf.dfa, scripts/options.awk, pngconf.h y png.h, en la copia
privada. bank/libpng-lf-inputs.json registra hashes y cantidad de CRLF removidos;
no se alteró ningún otro byte en esos cuatro archivos. El awk existente es
/usr/bin/gawk: no se diagnostica una falta de ese paquete.

Build reanudado con el mismo target/build y salida nueva build-mapping-v2.
Al reanudar, Ninja regenera CMake por los cambios de infraestructura. Los
warnings PkgConfig y ALSA no encontrados se mantienen como tales: no justifican
por sí solos instalar paquetes. Consultar el result.json terminal de v2 antes
de afirmar enlace. Sigue sin ejecutarse ningún diagnóstico gráfico.

En paralelo, mapping-api-v1 compila únicamente el TU del main con el comando
de compile_commands.json, cambiando solo -o hacia un objeto local separado.
No modifica el objeto del build ni ejecuta el resultado. Su result.json y
compile.log registran el resultado cuando el proceso termina; este checkpoint
no presupone éxito de esa comprobación.

## Reanudacion 23-nov: libusb y sonda funcional

Antes de relanzar se comprobaron procesos WSL: no habia cmake/ninja/cc1plus activos.
Build-mapping-v2 termino con salida 1: libusb/os/linux_udev.c no encuentra libudev.h.
No produjo ejecutable. Se reconfiguro el MISMO build (sin limpiar) mediante
configure_f952_linux.py, configure-native-v4, argumento -DLIBUSB_ENABLE_UDEV=OFF.
Es una opcion existente de libusb: compila linux_netlink.c en lugar de linux_udev.c.
Configure salida 0; no se instalo ningun paquete. Build-mapping-v3 registra la
reanudacion incremental y su resultado terminal cuando finalice.

La sonda E2 revisada es linux-f952-probe-final.log, SHA256
78cc3a51d7619e837e00a93cfbc5af1da737626f2cf3b2f3d895e5f88d51276d.
Su informe es LINUX-F952-PROBE-REPORT.md en el worktree de recuperacion E2.
Acredita llvmpipe, creacion de dispositivo, robustez habilitada, copia 4096 bytes,
fence, cero diferencias y salida 0. La reserva ocurre antes de crear dispositivo;
no sustituye el mapa del proceso real. run_f952_linux_mapping.py fija ese hash,
registra stdout/stderr y hashes del ejecutable y nunca declara PASS visual.

Mapping-api-v1 quedo sin salida terminal: no cuenta como evidencia.
Mapping-api-v2 compilo el TU del main con flags reales, salida 0, compile.log vacio.
Su objeto separado no se incorpora manualmente al build. Este checkpoint no
acredita enlace, mapas ejecutados, P0/N1/P1, readbacks ni PNG.

## Bloqueo terminal de reanudacion

Build-mapping-v3 termino con salida 1 en 1383/1784: CMake intento crear el
symlink externals/protobuf/protoc -> protoc-36.0.0; DrvFS/NTFS devolvio
Operation not permitted. Libusb netlink compilo y enlazo correctamente.
Se intento en el hook privado set_target_properties(protoc PROPERTIES VERSION "").
Build-mapping-v4 regenero y compilo incrementalmente (402 acciones restantes),
pero termino salida 1: VERSION vacia produce protoc- y aun exige symlink.
Ese ajuste ineficaz fue retirado del hook; el cache/build fallido queda preservado
sin limpiar. Se necesita regenerar antes de reanudar con una correccion revisada.

Dos intentos fallidos del mismo problema: se solicita revision del Investigador
segun instruccion del equipo. Propuesta para revisar, NO aplicada ni comprobada:
eliminar por completo la propiedad VERSION del target protoc (no asignar cadena
vacia), por ejemplo set_property(TARGET protoc PROPERTY VERSION), y comprobar
las reglas Ninja antes de reanudar. Alternativa: salida de protoc fuera de DrvFS,
con ruta y procedencia registradas; no requiere instalar paquetes.

No hay procesos cmake/ninja/cc1plus propios activos al cerrar. No existe
 ejecutable e3_f952_linux_mapping enlazado, ni ejecucion del corte real de mapas,
P0/N1/P1, readback o PNG. resume-terminal-manifest.json en out/e3-f952-linux
registra revision, hashes, salidas y limites. Logs originales conservados.

## Correccion protoc validada (23-nov)

Por instruccion del orquestador tras revision del Investigador, el hook diferido
(privado, ejecutado despues de incorporar protobuf) elimina VERSION mediante
set_property(TARGET protoc PROPERTY VERSION), sin valor. Configure-native-v5
salida 0 e imprime E3 protoc VERSION SET=0. protoc-gate-v1 registra comandos,
logs y hashes: reglas de enlace sin cmake_symlink_executable; build protoc salida
0; protoc --version salida 0; generacion real de shadnet.pb.cc/.h en directorio
nuevo salida 0 y regla Ninja ShadNet original salida 0. No se borraron ni movieron
los ejecutables versionados ni logs de intentos previos. Adaptacion exclusiva de
build; no modifica semantica del renderer.

Build-mapping-v5 reanudo 388 acciones restantes. Aparecio un fallo nuevo:
src/imgui/notifications_layer.cpp usa std::optional sin incluir <optional>.
Se agrego solo esa cabecera en source privado. bank/notifications-optional.json
registra hashes antes/despues; notifications-optional-before.cpp conserva entrada.
El build aun debe terminar los trabajos que ya tenia en curso y reanudarse para
comprobar la correccion. No se acredita enlace ni ejecucion grafica en este punto.

Build-mapping-v5 termino salida 1 por la cabecera ausente. V6 reanuda el mismo
build (381 acciones); notifications_layer.cpp ya compilo correctamente.
El proceso sigue activo: no es un resultado terminal ni PASS de renderer.

## V6 terminal: bloqueo std::ranges::to

Revisados procesos y logs antes de repetir: V6 termino salida 1; no hay
cmake/ninja/cc1plus activos. notifications_layer.cpp compilo correctamente.
Nuevo fallo en src/common/logging/log.cpp:292,301,303,305: std::ranges::to no
existe con el toolchain g++-13/libstdc++ instalado. Un intento de build completo
por esta causa; no se relanzo. La prueba minima aislada ranges-to-gate-v1 incluye
<ranges>, <string> y <vector> y reproduce la misma carencia, salida 1.
El PASS previo expected/span/format solo cubria esas capacidades, no toda C++23.
La busqueda literal en source/src localizo las cuatro apariciones en log.cpp.
No se modifico log.cpp ni se instalo o reinstalo software. Se conserva el build.

ranges-to-blocker-manifest.json fija revision, logs, comandos, hashes y limites.
No hay ejecutable del banco enlazado; no se ejecutaron mapas, P0/N1/P1 ni PNG.
Propuesta pendiente de revision: adaptar exclusivamente esas conversiones de
logging a construccion explicita de strings/vector en la copia, con comprobacion
del parser frente al original; alternativamente toolchain con ranges::to, que
requeriria evaluar alcance de instalacion. No aplicada ninguna de esas vias.

## Compatibilidad logging validada, 23-nov

Aplicado solo en copia privada source/src/common/logging/log.cpp el cambio
indicado por el orquestador tras revision del Investigador: vector<string> y
emplace_back(part.begin(),part.end()) para materializar views::split; se eliminan
las tres conversiones de elementos ya string. Conserva views::split y size!=2;
no usa Common::SplitString. Patch reproducible en scripts/patches/f952-log-ranges-compat.patch.
Original y hashes: bank/log-ranges-before.cpp y bank/log-ranges-compat.json.
No cambia toolchain ni semantica del renderer.

log-compat-gate-v1 contiene copia byte a byte del probe3.cpp del Investigador,
compilado con g++-13 -std=c++23 y ejecutado con salida 0. La salida coincide
linea por linea con out/inv-ranges-to-probe-20261123/run3.log: filtro vacio,
delimitadores, tokens validos/rechazados y claves/valores vacios conservados.
No es una nueva ejecucion del original ranges::to en GCC14; reutiliza la revision
y el oraculo entregados. La compilacion aislada de log.cpp usa compile_commands
real con -o separado, sin incorporar manualmente objetos al build. Consultar su
result.json terminal antes de afirmar exito de la TU o reanudar el build.

## Resultado terminal V7 y bloqueo UUID

log-compat-gate-v1: probe-build/probe-run/compile-tu salidas 0; log.o separado.
Comparacion exacta por lineas con run3.log del Investigador sin diferencias.
V7 compilo log.cpp en el target completo, superando el antiguo ranges::to.
V7 termino salida 1 tras 95 acciones: kernel/kernel.cpp:35 no encuentra
uuid/uuid.h. Un intento por esta causa, sin repetir. uuid-blocker-v1 registra
consultas dpkg y rutas: uuid-dev ausente; faltan cabecera y libuuid.so; existe
libuuid.so.1. f952 llama uuid_generate en sceKernelUuidCreate y enlaza uuid.
No se sustituyo esa funcion, no se instalo nada y no se modifico el renderer.
Build incremental y todos los logs anteriores conservados. Sin procesos de build
activos al cerrar; sin ejecutable enlazado, mapas ejecutados, readbacks ni PNG.
Manifest local: out/e3-f952-linux/uuid-blocker-v1/manifest.json.
Se requiere resolver la dependencia de desarrollo UUID antes de continuar;
no se afirma que sea la ultima dependencia pendiente del cierre completo.
