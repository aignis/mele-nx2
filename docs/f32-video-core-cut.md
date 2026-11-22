# F3.2: primer corte offscreen, dependencias verificadas

Estado 22-nov: bootstrap offscreen y primer CS original ejecutados en PC con datos
controlados. F3.2 sigue abierta: segundo CS, caches de recursos, imagen storage,
compute->compute, alias y escena real pendientes.
Responsable E1. Referencia upstream local: shadPS4 `9ac8b23bdc0f278d5b41ae5b0181cf142deba0f9`.
Se conserva `me1_replay` como referencia. El candidato FTP F2.2 no cambia.

Se ha cotejado el diseno del Investigador (traza del orquestador, seccion de integracion,
22-nov) con las fuentes locales. La inspeccion cubre 36 unidades cpp de Liverpool,
renderer_vulkan, buffer_cache, texture_cache, page_manager y cache_storage.
Su cierre de includes entre comillas alcanza 189 ficheros / 42.759 lineas;
no es una lista de enlace completa ni una estimacion del codigo que debe adaptarse.
Evidencia con SHA-256 por fuente: `out/f32-preflight/source-closure.json`.
No se ha copiado el backend ni escrito un sustituto propio para sus caches.

## Dependencias anteriores a ejecutar el banco

| Dependencia comprobada | Fuente upstream | Siguiente accion E1 | Criterio de cierre |
| --- | --- | --- | --- |
| Bootstrap Vulkan offscreen | `renderer_vulkan/vk_instance.cpp:92-95` | Extraer/reutilizar la inicializacion del dispositivo del constructor con WindowSDL, conservando Scheduler/Runtime | Dispositivo y colas validos sin ventana; creacion/destruccion repetible |
| Memoria guest no es puntero host | `amdgpu/regs_shader.h:250-258`, `amdgpu/pm4_cmds.h:694-703` | Adaptar GetParams, descriptor/fetch reads, indirect buffers, DMA, waits y escrituras EOP/EOS a traduccion acotada por rango | Base host distinta de guest, reads/writes validos; overflow, hueco y fin de rango rechazados |
| Backing pages y coherencia CPU/GPU | `vk_rasterizer.cpp:43`, `texture_cache/texture_cache.cpp:30-49`, `buffer_cache/buffer_cache.cpp:450-469` | Alimentar Core::Memory CopySparseMemory/TryWriteBacking/ClampRangeSize y mapa de paginas desde Capture; mantener claves guest | Lecturas cruzando paginas y escrituras GPU reflejadas antes del consumidor |
| PageManager y notificaciones de plataforma | `page_manager.cpp:421`, `amdgpu/liverpool.cpp:71,184,729,751,852` | Adaptar invalidacion conservadora y etiquetas/interrupciones, sin introducir proteccion de paginas de Horizon no acreditada | Ningun acceso guest exige una direccion host identidad ni queda esperando una etiqueta sin productor |
| Arena sparse y tabla BDA | `buffer_cache/buffer.cpp:116`, `buffer_cache/buffer_cache.cpp:78-102` | Consultar sparseBinding/sparseResidencyBuffer/BDA y cola sparse en el dispositivo del banco; mantener implementacion upstream si estan disponibles | Capacidad consultada y binds completados; fallback no sparse requiere un corte separado si falta |
| Dispatch generico sin sustituciones | `vk_rasterizer.cpp:338,432` | Desactivar en el modo de comprobacion ExecuteShaderHLE y los tres IsComputeImageCopy/MetaClear/ImageClear, sin cambiar la referencia | Contar pipeline CS original y dispatch Vulkan; cero sustituciones; fallo explicito si no se puede ejecutar |
| Alias imagen/buffer y barreras | `buffer_cache/buffer_cache.cpp:469-537`, `vk_rasterizer.cpp:52-55` | Reutilizar SynchronizeMemoryFromImage/TileManager y callback de submit, conservar acceso escrito y barreras | Productor RT -> lectura CS -> escritura CS -> lectura de dibujo ve el ultimo contenido |

Los paths de la tabla son relativos a `src/video_core/`, salvo Core::Memory que esta en
`src/core/memory.h` (CopySparseMemory:257, TryWriteBacking:259).
El constructor headless existente solo crea VkInstance y enumera dispositivos: no sirve
por si solo para construir Rasterizer. No se ha intentado ejecutar con un VkDevice nulo.
La inicializacion con ventana tambien arrastra SDL/ImGui. El cierre de fuentes arrastra
configuracion, logging, debug, VideoOut, IRQ, VMA, Vulkan-Hpp, fmt, Boost, xxhash y Tracy.
El binario/lib de shadPS4 compilado localmente no acredita un target de biblioteca offscreen.
Estas son dependencias de integracion, no una prueba de incompatibilidad del driver.
La falta de prueba de consola no bloquea las adaptaciones y comprobaciones PC.

## Entradas y orden de flip_2268

La referencia historica `out/shepard-contour-check/2268.txt` acredita:
- Copia seq 19, antes del draw 17.
- Copia seq 96, despues del draw 82 y antes del 83.
- Fuente guest `0x7cb68000`; destino guest `0x7c370000`; dimension declarada 1920x1088.
- Los draws 83, 88 y 92 leen el destino de la segunda copia.
- CS original de copia `0x4b803f00`, GCN SHA-256 `79c8da4b17e864dce55e1e842e51aca77e65af6bb384a1642515717d898e1c60`.
- Segundo CS distinto `0x4b804100`, GCN SHA-256 `e971e0c067e83f603a4c594266bb203c674b6f8c17f3f9d264efd9f57da4fd83`.
- Identidades cotejadas en las solicitudes reales request-56 y request-55 del corpus
  `out/shader-package-corrected/requests`; inventario `out/f32-preflight/two-cs-inventory.json`.

La referencia usa una sustitucion especializada: esos logs NO acreditan dispatch generico.
La fuente relevante contiene draws anteriores. Los .me1req registran lecturas necesarias
para compilar/resolver shaders (codigo, registros, descriptores), no el contenido GPU
producido por el draw 82. No deben usarse solos para afirmar que el CS copia la escena real.
El banco debe ejecutar ese prefijo productor o cargar un snapshot GPU exportado en esa
frontera con layout/pitch/tiling documentados. En el segundo caso solo acredita el CS y sus
recursos; no valida que Liverpool ejecute correctamente los draws productores del prefijo.
El extent en bytes se obtendra de los descriptores y tiling, no de ancho*alto de un PPM.

## Comprobaciones pendientes del primer banco

| Control | Estado | Evidencia necesaria |
| --- | --- | --- |
| Original CS copia y segundo CS | Pendiente | Dispatch real, bindings y readbacks, no reconocimiento de firma |
| Fuente/destino y orden seq19/96 | Orden de referencia cotejado; backend pendiente | Snapshot anterior y posterior de los rangos tocados y consumidores |
| Alias exacto e imagen/buffer | Pendiente | Recursos con mismo backing; coherencia despues de productor y barrera |
| Solapamiento parcial | Pendiente | Respetar semantica/orden definido del CS; no asumir memmove para invocaciones en carrera |
| Descriptor mutado con mismo shader | Pendiente | Nuevo rango/formato/dimension efectivo; no reutilizar binding viejo |
| Descriptor indirecto mutado con user_data intacto | Pendiente | Cambio detectado sin depender del valor del puntero de tabla |
| GCN modificado en misma direccion | Pendiente | Identidad por contenido e incompatibilidad de variante detectadas |
| Rango guest invalido | Pendiente | Rechazo antes del acceso host, sin lectura o escritura fuera de captura |
| Hashes del replay | Referencias historicas disponibles | Coincidencia se informa aparte; no prueba por si sola correccion visual |
| Correccion visual | Pendiente | Inspeccion de imagenes y contorno; preservar hashes no corrige una referencia defectuosa |
| Hardware Switch | Pendiente | Capacidades, estabilidad y medidas reales; no condiciona avanzar el banco PC |

Siguiente bloque: bootstrap offscreen y adaptador de memoria guest, reutilizando las
clases upstream; despues una frontera CS con productores/consumidores y controles de
alias. No ampliar el replay como renderer en vivo ni sustituir el CS por copia Vulkan.


## Primer bloque compilado y ejecutado (22-nov)

`renderer/offscreen/bootstrap.cpp`, `guest_memory.h` y `compute_case.h` forman un banco
independiente. No modifica el replay, el NRO F2.2 ni los archivos del FTP. La compilacion
incremental reutiliza las clases originales Instance, Scheduler, Runtime, Buffer,
DescriptorHeap y ComputePipeline y las funciones TranslateProgram / EmitSPIRV.
El bootstrap completa el constructor headless con el cuerpo de inicializacion de
dispositivo del constructor de ventana, sin crear ventana, Presenter ni estado ImGui.
La copia adaptada se genera fuera de Git y conserva el SPDX upstream.

Se reutilizan los objetos COFF del build local de shadPS4, sin main ni vk_instance;
el segundo se recompila con la adaptacion. `out/f32-bootstrap/provenance.json` registra
commit upstream, cambios locales preexistentes, fuente Instance y SHA-256 de cada objeto.
Es un banco incremental PC que requiere ese build, no un port autocontenido ni un target
Switch. Las modificaciones locales anteriores de framecap/memoria no se alteran.
El shader se compila con el recompilador upstream del mismo banco, no con el archivo C
ABI de F2.2. No se usa el parcheo heuristico de punteros del antiguo framecap_runner.

### Comando reproducible desde la raiz de me1-sw2

```powershell
python out/wt-job-memory/scripts/extract_f32_guest_range.py --capture out/jobdump/run-20261121-menu2/flip_2268.me1cap --guest 0x50d9f340 --size 1152 --out out/f32-preflight/const-full.bin
python out/wt-job-memory/scripts/build_f32_offscreen.py --upstream C:/src/shadPS4 --out out/f32-bootstrap --request out/shader-package-corrected/requests/request-56.me1req --constant out/f32-preflight/const-full.bin
```

Requiere clang-cl, llvm-lib y lld-link instalados; incluye y enlaza las dependencias del
`C:/src/shadPS4/build/build.ninja` existente. `bootstrap.cpp` tambien puede ejecutarse sin
argumentos para comprobar solo memoria y el fill/readback mediante Runtime.

### Resultado ejecutado y limites

- GPU NVIDIA GeForce RTX 2080 Ti. SPIR-V validado con spirv-val para Vulkan 1.3.
- Memoria guest: direccion host distinta de guest, lectura/escritura que cruza pagina,
  propietario externo liberado y siete controles negativos de rangos/mapeos. Las
  escrituras invalidas no modifican parcialmente el backing.
- El adaptador conserva backing compartido y traduce rangos con comprobacion de overflow;
  Translate exige un unico rango de backing. Este corte admite descriptores inline. La
  compilacion de SRT indirectas sigue pendiente de adaptar; el banco no se ofrece como
  cargador seguro de solicitudes arbitrarias ni integra aun Core::Memory/PageManager.
- GCN de request-56: CS `0x4b803f00`, SHA-256
  `79c8da4b17e864dce55e1e842e51aca77e65af6bb384a1642515717d898e1c60`.
  Se entrega al compilador mediante un span host traducido y acotado; el pgm_base y
  los bindings conservan direcciones guest. No se reconoce la firma para elegir una
  operacion sustituta. El oracle de copia pertenece exclusivamente a esta fixture.
- Recursos efectivos: constante 1152 B en `0x50d9f340`, fuente 8355840 B en `0x7cb68000`,
  destino 8355840 B en `0x7c370000` y flatbuf real de los user registers.
  Fuente inicializada con patron conocido; destino inicializado a 0xcd. Ningun recurso dummy.
- Un dispatch 1x1x1, workgroup original 64x1x1. Comparados los 8355840 bytes del destino:
  primeros 256 coinciden con la fuente y los 8355584 restantes conservan 0xcd. Readback
  invalidado y escritura de vuelta al backing guest tambien comparada byte a byte.
- Se preservan los recursos hasta Scheduler::Finish. Hay flush de escrituras host,
  barrera host->compute, seguimiento de accesos Runtime, barrera compute->host,
  finalizacion y invalidate antes de lectura CPU.
- Se llama directamente a ComputePipeline/dispatch. ExecuteShaderHLE y las tres
  heuristicas IsComputeImageCopy/MetaClear/ImageClear no forman parte del recorrido.
  Control negativo `ME1_F32_SKIP_DISPATCH=1`: termina con exit 1 y fallo de comparacion,
  confirmando que el patron no aparece sin ejecutar el shader.

Evidencia: `out/f32-preflight/compute-final.txt`, `negative-skip.txt`, `spirv-val.txt`,
`executed-result.json`, `const-full.bin.json` y `out/f32-bootstrap/provenance.json`.
Resumen versionado: `docs/f32-first-executed.json`. No se atribuye un rendimiento ni
una mejora visual a este banco. No se han vuelto a ejecutar las series de replay.
DescriptorHeap y VkPipelineCache se usan para el pipeline del caso; las caches
BufferCache/TextureCache y la ruta Liverpool completa todavia no estan conectadas.

### Procedencia elegida para la frontera del draw82

Se elige exportar la frontera GPU del replay de referencia justo antes de seq96 / draw83,
despues de sus productores hasta draw82, en `flip_2268` de `run-20261121-menu2`.
La exportacion debera registrar direccion guest, formato, pitch, tiling, extension completa,
orden y hashes; la preparacion tiled se reutilizara de TileManager. Esa exportacion GPU
esta pendiente: `const-full.bin` es solamente backing CPU del buffer constante en el
mismo flip (offset de fichero 917066084), no el RT del draw82.
El primer resultado ejecutado usa una fuente sintetica conocida, no afirma que copie la
escena real ni valida Shepard. Correccion visual y conservacion de hashes siguen pendientes
por separado. El criterio de dos CS de la decision 261 aun no se considera alcanzado.
