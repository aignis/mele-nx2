# F3.2: primer corte offscreen, dependencias verificadas

Estado 22-nov: preflight de fuentes terminado; banco no integrado ni ejecutado.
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
