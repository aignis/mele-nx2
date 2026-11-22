# Paquetes de shaders: destino principal Switch 2

Se reutiliza `gcn_shader_serialize/deserialize` y el resolvedor valida identidad GCN,
etapas, direccion, runtime, perfil y `gcn_shader_is_compatible` con los recursos actuales.
La carga precede a las dos rutas de traduccion, VS/PS y CS. Los recursos se reconstruyen
por draw. La generacion y la validacion grafica tienen estados independientes.

## Estado local, 22-nov

- Corpus Windows: 112 variantes; conserva los 16 hashes de referencia y no traduce al cargar.
- Productor Switch ejecutado en PC bajo hosrun: 112 compilaciones AArch64 con el archivo
  reproducible del worktree; genera 112 variantes y vuelve a cargar el archivo con cero
  traducciones. Las 112 solicitudes reales conservan compatibilidad, recursos y flatbuf.
- Paquete Switch local: `out/pipeline-cache-check/native-package/sdmc/shaders-switch.me1spk`,
  1.842.022 bytes, SHA-256 `31fc1cc5b32183399a579aeea3e2066ab5decd9bca6bb522bb5dd52215dde8b6`.
- Validacion grafica del paquete Switch: pendiente de consola. La generacion nativa y
  las consultas de recursos no acreditan imagenes, cobertura del juego ni rendimiento.
- El fallo universal antiguo sigue reproducible: `request-14` de Windows se rechaza en
  AArch64 por runtime nativo. No bloquea el candidato segun la decision 253. El productor
  AArch64 genera y resuelve ese mismo estado mediante blobs de destino Switch.

## Formato y contrato de destino

`ME1SPK02`: magic de 8 bytes, SHA-256 estandar del payload en 64 caracteres y payload.
Enteros del contenedor: u32 little endian. Payload: string destino, string ID del traductor,
numero de entradas; por entrada, string clave, longitud y blob. Los strings incluyen
longitud u32. Destinos admitidos: `windows-x64-msvc` y `switch2-aarch64-libounce`.
El destino se comprueba antes de deserializar. No se promete un contenedor universal.
El formato antiguo ME1SPK01 se rechaza en el runtime de producto por carecer de destino;
solo el banco experimental del resolvedor permite leerlo explicitamente para reproducir
la diferencia de ABI. No se deben cambiar etiquetas de destino para compartir blobs.

Los blobs conservan formato 11/f4 y parte de su representacion nativa. El ID cubre fuentes,
cabeceras, dependencias, shim y modo del traductor. En modo MSL tambien incluye SPIRV-Cross
realmente enlazado. El candidato usa Vulkan sin MSL. El productor y el NRO usan el mismo
archivo `.a` de Switch; conservar su hash y regenerar paquetes al cambiar fuentes/toolchain.

Limites: archivo 128 MiB, 4096 entradas, strings 4096 bytes, blob 16 MiB, GCN 1 MiB.
El decoder limita cantidades antes de reservar vectores/mapas/strings y aplica un
presupuesto acumulado de 32 MiB; flatbuf hasta 1.048.576 dwords. Los bitsets se codifican
por palabras u64. La integridad cubre destino, contrato, claves y blobs. Escritura mediante
temporal y reemplazo. Todos los paquetes y las solicitudes de captura quedan fuera de Git.

## Capturar solicitudes reales en PC

El banco exporta registros y lecturas usadas para identidad, compatibilidad, recursos y
flatbuf. No es un corpus construido con estados sinteticos. Desde la raiz del proyecto:

```powershell
New-Item -ItemType Directory -Force out/shader-native/requests
python out/wt-job-memory/scripts/validate_shader_package.py --root . --replay out/pipeline-cache-check/me1_replay_candidate.exe --out out/shader-native --probe-prefix V:/masseffect/me1-sw2/out/shader-native/requests/request-
```

Genera, inspecciona, verifica y reproduce cuatro menus, titulo alternado y ocho frames de
pelicula; exige 16 hashes coincidentes y cero llamadas a gcn_compile en la carga. Tambien
prueba corrupcion, contrato/destino incompatible y variantes ausentes. `JOB_CACHE compilations`
conserva el significado historico de misses residentes, que incluye deserializaciones;
`SHADER_PACKAGE compiles` es el contador de llamadas al traductor.

Comandos independientes del replay:

```powershell
$env:ME1_REPLAY_DIAG='0'
$env:ME1_LIVE_CHAIN='1'
$replay='out/pipeline-cache-check/me1_replay_candidate.exe'
& $replay --shader-package-generate out/pc.me1spk --job-seq out/jobdump/run-20261121-menu2/flip_1686.me1cap
& $replay --shader-package-inspect out/pc.me1spk
& $replay --shader-package-verify out/pc.me1spk
& $replay --shader-package out/pc.me1spk --shader-no-compile --job-seq out/jobdump/run-20261121-menu2/flip_1686.me1cap
```

## Producir el paquete Switch en PC

```bash
bash out/wt-job-memory/scripts/produce_switch_shader_package.sh \
  /mnt/v/masseffect/me1-sw2/out/shader-package-corrected/requests \
  /tmp/me1-hos-build/src/hosrun \
  /mnt/v/masseffect/me1-sw2/out/pipeline-cache-check/native-package
```

Requiere el hosrun local adaptado al arranque libounce, acreditado previamente en
`out/movie-arch-compare/RESULT.txt`. El script compila con el SDK Switch, enlaza el archivo
reproducible del worktree y ejecuta el productor con hosrun. El resultado es
`sdmc/shaders-switch.me1spk` en el directorio de salida; `sdmc/producer.txt` separa las
compilaciones de generacion y la carga/verificacion sin traduccion. Un fallo retira la
salida parcial. Las lecturas registradas bastaron para las 112 variantes actuales; los
tours nuevos deben ampliar la evidencia desde sus capturas.

En consola el runtime busca `sdmc:/me1/shaders.me1spk`. Para validar cero traducciones,
crear `sdmc:/me1/f22/shaders.strict`: una variante ausente falla explicitamente y conserva
el ultimo frame presentado. Sin modo estricto se permite traducir una variante ausente.
Un archivo corrupto o un destino/contrato incompatible siempre falla explicitamente.
El marcador global `sdmc:/me1/shaders.strict` no se consulta ni activa el modo estricto.
El paquete permanece en `sdmc:/me1/shaders.me1spk`; FTP usa `/me1/shaders.me1spk`
y `/me1/f22/shaders.strict`. El NRO se entrega como `/switch/ME1-F22.nro`.
La cache Vulkan se crea en consola (`sdmc:/me1/pipelines.vkcache`); no transferir la de PC.
Validacion grafica, arranque del juego y persistencia SD reales pendientes de consola.

## Controles internos y memoria

```powershell
python out/wt-job-memory/scripts/test_shader_blob_limits.py --package out/pipeline-cache-check/corpus-pc-v2.me1spk --replay out/pipeline-cache-check/me1_replay_candidate.exe --out out/pipeline-cache-check/limits-v2
python out/wt-job-memory/scripts/test_gcn_build_id.py
```

Pasan los 23 contadores internos manipulados con digest exterior recalculado. El control
compute muta un V# inline con la misma clave y comprueba rechazo sin traducir, nueva variante
y restauracion de residencia; en ese control user_data cambia. El caso indirecto con
user_data intacto sigue en seguimiento R8. Al salir, DIAG OFF conserva en RAM y vuelca
`LIFT_PERF SHADER_PACKAGE`: compiles, hits, misses, entries, strict y target.

## Revision de entrega F2.2 (22-nov)

El marcador estricto esta aislado en `/me1/f22/shaders.strict` (archivo vacio).
El antiguo `/me1/shaders.strict` puede permanecer: este candidato no lo consulta.
La sonda nativa `runtime/switch/test/test_shader_package_paths.cpp` ejecuta el init real:
solo global => strict=0; solo F2.2 => strict=1; ambos => strict=1;
ninguno => strict=0; F2.2 sin paquete => rechazo explicito.
Carga 112 variantes y resuelve una solicitud real compatible sin traducir.

```bash
bash scripts/test_shader_package_paths_hosrun.sh /path/to/native.me1spk /path/to/hosrun /path/to/test-output /path/to/requests
```

Esta prueba acredita arranque del NRO de prueba y carga del paquete bajo hosrun;
no acredita arranque del juego, graficos ni persistencia SD/Vulkan en consola.
Los controles estaticos y hashes del candidato se registran en `docs/f22-release-manifest.json`.

## Desarrollo f5, aun sin candidato de consola

Las rutas de F22 anteriores describen el NRO archivado ce384342 y permanecen
intactas en FTP. El runtime en desarrollo usa modo normal por defecto y consulta
`sdmc:/me1/shader-mode.txt` (`normal` o `strict`), o ME1_SHADER_MODE en el banco PC.
Los dos marcadores historicos no activan strict en esta implementacion nueva.
El paquete sigue en `sdmc:/me1/shaders.me1spk`; un contrato invalido permite respaldo
en normal y se rechaza en strict. El banco de rutas se ha alineado con esta politica.

La seleccion exige bitset/especializacion exactos y las referencias funcionales
siguen comprobadas. El contrato f5 obliga a regenerar los paquetes. Los primeros
misses normales conservan evidencia acotada en RAM y se exportan al cierre como
`sdmc:/me1/shader-miss-<tick_ns>-<motivo>.me1req` (ME1REQ03), consumible por el
productor de la misma ABI/contrato. Los archivos parciales se rechazan.

Comandos, limites, pruebas PC/AArch64 y las dependencias abiertas del corpus en
[shader-contract-review-20261122.md](shader-contract-review-20261122.md). No se
acredita cobertura de 995 ni correccion visual por estos bancos. Revision del
Investigador, contraste de 0498 y prueba grafica de consola pendientes.
