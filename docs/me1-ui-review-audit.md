# Auditoría de la revisión de ME1-UI

Auditoría de [`me1-ui-review.md`](me1-ui-review.md) (commit `df48d86`, rama `review/me1-ui-9ca95d7`), contrastada con el código del árbol ejecutado en consola, `9ca95d7`. Corte del 22 de noviembre de 2026. Las referencias a líneas son de `9ca95d7`.

## Resumen

El informe documenta bien los síntomas, pero no ataca las causas. Las métricas que da por buenas (pico PM4, mejoras de 2–5 % en PC) no son las que bloquean el juego. Quedan tres problemas de fondo sin resolver:

1. La película cae siempre a CPU por una guarda de identidad mal planteada.
2. El proceso agota el heap entero. Esto explica la reserva fallida de 64 B, el `std::bad_alloc` y, probablemente, la pantalla blanca.
3. El render es síncrono con el guest y cuesta unos 500 ms por fotograma de menú, así que 60 FPS no es alcanzable con la arquitectura actual.

Además, todos los hilos del guest corren como fibras en un solo núcleo. La sección «Estrategia para 60 FPS» compara la arquitectura con otros proyectos (LostOdysseyRecomp, shadPS4, OunceVK, Xenon-Recomp) y propone un plan por fases.

## Comprobaciones realizadas

| Afirmación del informe | Resultado |
| --- | --- |
| NRO de 133.316.664 B con SHA-256 `ed6acef9…` | Coincide: `out/wt-e1-integrated-ui-movie/runtime/switch/runtime-lift-c42-toc-yield-integrated-ui-movie-gfx.nro`. |
| 172 bytes GCN del PS de película en `0x56c24200` con SHA-256 `b2d220f5…` | Coincide, extraído de `out/jobdump/run-20261122-movie/flip_001.me1cap`. |
| Commits citados | Existen todos. Varios no son los que están en el árbol probado (ver «Correcciones al documento»). |
| Rutas y scripts de reproducción | Existen. `out/gnm/frame20-shaders` lo usa el replay y el prefijo `~` de `--job-seq` está soportado. |

## Cambios técnicos recomendados

Ordenados por prioridad.

### 1. Película: identificar el PS por su código GCN, no por el SPIR-V traducido

**Dónde:** `renderer/replay/me1_replay.cpp:3309` (`movie_convert_compatible`).

**Problema:** la ruta GPU solo se activa si el SHA-256 histórico del SPIR-V traducido es `13e74b3e…`. El conversor no usa ese SPIR-V: `MovieConverter::init` crea sus propios pipelines con `kMovieConvertY` y `kMovieConvertC`. El hash solo sirve para identificar el shader, y el SPIR-V es la identidad más frágil posible. Cualquier diferencia del traductor, de la especialización por descriptores o de la compilación lo rompe. En Switch se rechazaron las 380 rutas (`GPU=0`, `respaldo=380`, 380 motivos `ps_hash`).

**Cambio:**
- Comparar el hash de los bytes GCN de entrada (`b2d220f547fa3aad9700d30ac1a8e012d63f2e9c02dae18b1539afd57aa9c554`, ya verificado en PC).
- Mantener las comprobaciones de recursos, bindings 0–4, imágenes y salidas de compute que vienen después. Son las que garantizan que el conversor es aplicable.
- Mientras se valida, guardar en `detail` los primeros 64 bits del hash obtenido. El siguiente run en consola diría directamente qué salió, sin otra sonda.
- Validación propuesta en el propio informe: ocho hashes de imagen más controles negativos (PS alterado, bindings permutados).

### 2. Película: no recrear el conversor en cada fotograma

**Dónde:** `render_vulkan_frame`, `MovieConverter converter;` local (cerca de `me1_replay.cpp:3427`).

**Problema:** en cada fotograma de película se crean y se destruyen dos pipelines de compute, un layout, un descriptor set layout y un descriptor pool. En Switch, crear pipelines es caro.

**Cambio:** crear el conversor una vez y guardarlo en `VkContext` (o junto a la caché de pipelines del dispositivo).

### 3. Memoria: buscar quién agota el heap

**Evidencia:** en run25 falló una reserva de **64 B** para `draw_snapshot`, en el camino principal y en el de respaldo. En `ME1-UI`, `std::bad_alloc` al traducir `VS[0]` (flip 1059). Con un heap de unos 9,3 GB (override del loader, según `lift_guest_arena.c`) y una arena guest de 3,5 GiB, que falle una reserva de 64 B significa que el proceso se quedó sin memoria. Algo está reteniendo varios GB. Las mejoras de pico PM4 del informe (34.085.352 → 677.072 B) trataban un síntoma.

**Cambio:**
- Registrar cada N jobs (por ejemplo, cada 16) la memoria viva por propietario y el total reservado en Vulkan (contando `vkAllocateMemory` y `vkFreeMemory`, o con `VkAllocationCallbacks`). *Corrección:* `mallinfo` no sirve, porque devuelve ceros en la libounce usada (decisión #228). El equipo ya conserva memoria por propietario en `4d5d56d`.
- Mirar la pendiente. Si crece de forma lineal es una fuga, y hay que aislar qué componente la tiene: caché de imágenes de compute, caché de texturas, staging, `ShaderCache`, recursos por job o driver.
- Corregir la instrumentación existente:
  - `lift_guest_arena.c` (`log_heap`) usa `mallinfo`, que en esta libounce devuelve ceros (decisión #228). Sus cifras no valen.
  - `lift_perf_pm4_sample` calcula el margen como `TotalMemorySize − UsedMemorySize`. Si el heap ya viene mapeado entero por el loader, probablemente cuenta como usado desde el inicio, y ese margen no refleja el estado de malloc. No lo he podido comprobar en consola.

### 4. La pantalla blanca «bloqueada» probablemente es el backoff del renderer

**Dónde:** `gfx_sink` en `me1_replay.cpp` (`kGfxBackoffAfter = 20`, `kGfxBackoffMs = 30000`).

**Problema:** tras 20 fallos seguidos, el sink descarta todos los jobs durante 30 s y en pantalla se queda la última imagen presentada. Esto coincide con el `bad_alloc` y con el backoff que el informe registra en el flip 1059. Lo más probable es que el juego siga vivo y lo que esté parado sea el renderer.

**Cambio:** mostrar en el overlay que el renderer está en backoff (con el flip y la fase), para que no se confunda con un bloqueo del guest. La solución de fondo es el punto 3.

### 5. Rendimiento: desacoplar el render y medir dónde se va el tiempo

**Problema 1, render síncrono.** `lift_render_flip` (`runtime/switch/source/lift_render_job.c:251`) llama al sink en el hilo del guest. `gfx_run_call` espera a que el worker termine (`semaphoreWait(&w.done)`), así que el guest queda bloqueado durante todo el job. El «worker persistente» solo evita crear un hilo por job; no paraleliza nada. Además, antes de cada job hay 64 `me1_yield` (`LIFT_GFX_SETTLE`).

**Problema 2, coste por fotograma.** En PC un fotograma de menú cuesta unos 470–500 ms de pared y 359–375 ms de CPU (`flip_1686` y `flip_2268`). Eso es unas 30 veces el presupuesto de 16,7 ms. Las mejoras de 2–5 % de la tabla no cambian ese orden de magnitud. La caché de pipelines tampoco (684,7 → 670,1 ms), así que la creación de pipelines no es el coste dominante.

**Cambio:**
- Perfilar en PC (ETW, VTune, Tracy o similar) un fotograma de `flip_2268` y obtener el desglose de los 375 ms de CPU por función o fase. Mi sospecha son las copias de unos 57 MB por fotograma y el detile, pero falta el dato.
- En Switch la memoria es unificada: estudiar dar a la GPU la arena guest (o la región de memoria directa `0x40000000..0xE0000000`) directamente, con detile en compute, en lugar de copiar por job. OunceVK no anuncia `VK_EXT_external_memory_host`, pero tiene una ruta interna de importación (ver «Estrategia para 60 FPS», punto 4).
- Desacoplar el render del guest con una cola de jobs. Esto exige resolver la validez de la memoria guest referenciada (copia al encolar, o sincronización con las escrituras del guest).
- El parser único (`db0b73f`) sigue fuera del candidato: hoy el PM4 se analiza dos veces por job (sondeo en `gfx_thread` y análisis completo en `render`).

### 6. Controlar la versión del traductor que se enlaza en Switch

**Hechos:**
- Las tres copias locales de `runtime/switch/build-gcnlib/libgcn_recompiler.a` (en el repo principal, `out/wt-gfx` y `out/wt-yield-nro`) son idénticas (SHA-256 `e3900439…`). La más antigua es del 20-nov y la más reciente del 21-nov a las 07:49. Todas son anteriores a `f820235` (21-nov, 21:06), que añade al traductor `S_ORN2/NOR/XNOR_B32`, `S_*_SAVEEXEC_B64` y `S_CMOV_B32`. No hay ninguna copia más reciente en `V:`.
- `PROGRESS.md` registra las compilaciones con `GCNLIB_DIR=<build-gcnlib>`, sin indicar de qué revisión sale la librería.
- La regla de `runtime/switch/Makefile.gcnlib` solo depende de cada `.cpp`. Si cambia una cabecera, los objetos no se recompilan.
- `Makefile.gcnlib` reutiliza `out/shadps4_shader-build/gcn_build_id.h`, del 19-nov a las 00:54.

**Impacto:** he comprobado que el PS de película no usa ninguno de los opcodes de `f820235` (sus SOP1 son 3, 3, 4, 10 y 4). Esto no explica el rechazo `ps_hash`. Pero sí puede hacer que en Switch fallen shaders de UI que en PC traducen bien, lo que encajaría con texto o elementos ausentes. Habría que verificarlo con los shaders de UI.

**Cambio:**
- Compilar la librería en el mismo proceso que el NRO, desde el mismo árbol.
- Añadir dependencias de cabeceras (`-MMD -MP` e `-include $(OBJS:.o=.d)`).
- Generar `gcn_build_id.h` en el propio build de Switch.
- Incluir en el NRO el hash de las fuentes del traductor y registrarlo al arrancar.

### 8. La caché de shaders gráficos falla en cada fotograma y nunca libera

**Dónde:** `translate_stage` en `renderer/replay/me1_replay.cpp` (clave `ShaderKey`, huella `fnv1a(user_data, runtime)`) y `struct ShaderCache`.

**Problema:** la clave de la caché de VS y PS incluye los 16 dwords de `user_data`. Esos valores son punteros a recursos (SRT, constantes) que el juego cambia en cada draw y en cada fotograma. Es el mismo fallo que ya se corrigió para compute en `00fc988`: allí costaba 80–95 ms por flip en PC con solo 7 shaders, y se comprobó que el SPIR-V es idéntico con `user_data` distinto (`PROGRESS.md:1708-1709`). Para gráficos sigue sin corregir.

**Medición sobre las capturas** (registros `SPI_SHADER_PGM_LO_*` y `SPI_SHADER_USER_DATA_*` en cada draw; es una cota inferior de fallos, porque la clave real añade además el runtime info):

| Capturas | Draws por flip | VS: códigos / claves | PS: códigos / claves | Claves repetidas entre flips |
| --- | --- | --- | --- | --- |
| `run-20261121-padfix3`, flips 1700, 2500 y 4000 (la misma pantalla de título) | 85 | 23 / 85 | 32 / 73 | VS: 0 de 85. PS: 37 de 73. |
| `run-20261121-menu2`, flips 1686 y 1792 | 85 y 83 | 23 / 85 y 17 / 83 | 32 / 73 y 20 / 78 | VS: ninguna en los códigos comunes |
| `run-20261121-menu2`, flips 2066 y 2268 | 176 y 140 | 19 / 176 y 27 / 140 | 25 / 170 y 35 / 119 | VS: ninguna en los códigos comunes |

En una pantalla estática, cada fotograma en vivo traduce unos 85 VS y 36 PS que ya había traducido antes.

**Por qué los bancos no lo vieron:** los A/B de PC repiten la misma captura con un `JobRenderer` caliente. Los `user_data` son idénticos y todo da acierto. La consola paga esas traducciones en cada fotograma; los ~500 ms medidos en PC no las incluyen.

**Memoria:** `ShaderCache` nunca expulsa entradas. Cada clave nueva guarda un `gcn_shader` (unos 11 KB según el `static_assert` de `gcn_shader_cache.cpp`) y su SPIR-V dos veces (en el handle y en `CachedGraphics`). Los VS y PS de UI ocupan unos 3–7 KB (`out/gnm/frame20-shaders`). Mi estimación es de unos 20 KB por entrada y unos 2–3 MB por fotograma, es decir, unos 2–3 GB a los 1.000 flips renderizados. Es del mismo orden que el heap libre (unos 5,8 GB), y coincide con que los fallos de reserva aparecen hacia los flips 906–1059. Es una estimación: hay que confirmarlo con la medición del punto 3 y los contadores `shader_cache hits=… misses=…` que ya registra el replay.

**Cambio:**
- Usar como clave el hash del código GCN más el runtime info, igual que en `00fc988` para compute.
- Validar que el SPIR-V y los bindings coinciden con `user_data` distinto (ocho hashes de imagen y los 12 targets de 1686 y 2268).
- Añadir un límite o una expulsión LRU a `ShaderCache`.
- En el banco de PC, alternar flips distintos de la misma pantalla (1700, 2500, 4000), no repetir uno solo.

### 7. Shepard invisible

**Hipótesis principal, específica de consola (confianza alta):** la copia de escena que entrega a Shepard a los draws 83, 88 y 92 no se ejecuta en Switch.
- El replay reconoce el shader de copia por la firma de su SPIR-V traducido, comparada con una constante calculada en PC: `di.copy_shader = sha256_hex(spirv) == "f222aefb…"` (`me1_replay.cpp:5024`). Si no coincide, la cadena se salta la copia (`me1_rt_chain.inc:570`).
- Es el mismo mecanismo que rechazó la película 380 veces (`ps_hash`). La causa ya está localizada: sirit emite las capacidades SPIR-V iterando un `std::unordered_set` (`externals/sirit/include/sirit/sirit.h:1519`, `src/sirit.cpp:37`), y su orden cambia entre la STL de MSVC (replay de PC) y libstdc++ (Switch y QEMU). En la película son justo las 21 palabras distintas (`PROGRESS.md:1784` de `relevo/movie-arm-signature`). La firma de un shader traducido en Switch no puede coincidir con una calculada en PC.
- Encaja con lo observado: en PC, la silueta aparece desde que se reproduce la copia (#171, #172). Sin copia, PC mostraba lo mismo que hoy la consola.
- El arreglo de la película (`cd64155`) no cubre este shader. La constante `f222aefb…` sigue en todas las ramas recientes, incluida `e1/job-memory`.
- **Comprobación:** en consola con DIAG ON en el selector, `CHAIN_SUMMARY` debería mostrar `dispatches_copied=0` (en PC, con `flip_2268`, es 2). O bien traducir el shader de copia de `flip_2268` con `hosrun` en QEMU y comparar su firma.
- **Arreglo:** identificar la copia por el hash del código GCN, como hace `cd64155` con la película. Mejor aún, hacer determinista sirit (`std::set` o vector en orden de inserción), lo que también da el mismo SPIR-V en PC y en Switch para el paquete de shaders.

**Segunda capa, en ambas plataformas (confianza media):** incluso con la copia, en PC Shepard sale como silueta negra, sin iluminación. En `flip_2268`, la cadena omite 7 draws por «no render target» (sin color ni profundidad reconocidos: 16, 17 y 19 aparecen en PC y en consola), deja 18 de 20 dispatches de compute sin ejecutar y usa 22 texturas sustitutas (`out/live-pm4-single-check/after-menu-visual.log`).
- Los draws 16, 17 y 19, sin target de color, tienen pinta de pasadas de solo profundidad (por ejemplo, sombras). Si no se escribe ese mapa, el modelo puede quedar entero en sombra. Hay que volcar `DB_Z_INFO` y `CB_COLOR*_INFO` de esos draws y ver si después se muestrea esa dirección.
- Las 22 texturas sustitutas solo existen en el replay de PC (en consola, con la memoria viva, el log antiguo marca `tex_dummy=0`). Si fueran la causa, la consola mostraría a Shepard iluminado al arreglar la primera capa.
- En el fotograma del selector en consola (139 draws, `out/console/diag-close-101154/session.log`) también se omiten los draws 84, 85 y 89, junto a los que componen la escena. No hay captura de PC del selector (las de QEMU son 1686, 1792, 2066 y 2268), así que conviene capturarlo en QEMU.

## Correcciones al documento

1. **Codificación.** Hay 5 palabras con `?` en lugar de la tilde: «Diagn?stico», «verificaci?n», «pol?tica», «aplicaci?n», «instrumentaci?n». En las tres primeras filas de la tabla y en la de `6ad1053` y `1267e7e`.
2. **Hashes que no están en el árbol probado.** El informe dice que el candidato «conserva» o «incluye» estos cambios, pero cita los commits de las ramas de banco. En `9ca95d7` entraron con otro hash:

   | Citado | En `9ca95d7` | Cambio |
   | --- | --- | --- |
   | `39f3f6b` | `78ed05d` | Reuse validated guest textures across UI render jobs |
   | `51f1eb8` | `53e1d7e` | Batch UI texture copies in bounded staging space |
   | `6b7b70e` | `8d3cd6d` | Reduce PM4 snapshot heap pressure with sparse register pages |
   | `497ab6a` | `c27e2ff` | gfx: replay recognized surface copies in PM4 order |
   | `7d8ba2f` | `ef2c896` | gfx: crop safe scene copies to sampled extent |
   | `0714ea6` | `21728d8` | Present movie target directly without final CPU readback |
   | `f5f88fa` | `0df86cd` | gfx: convert movie compute planes on GPU |

   Conviene añadir esta tabla al informe.
3. **Commits de la rama de revisión.** El alcance cita `15963b2` y `d01139b`, pero en `review/me1-ui-9ca95d7` esos cambios son `99f3700` y `b1cb338`.
4. **Cifra contradictoria.** En la fila `038e1e6` → `db0b73f`, la pared del menú es 489,53 → 496,21. En la fila siguiente, `038e1e6` aparece con 496,21. O se copió mal un valor, o son series distintas y hay que decirlo.
5. **Cadencia que no cuadra.** «1,726 → 24,133 FPS» no sale de las medianas: 575,453 ms son unos 1,738 FPS, y 39,115 ms unos 25,57 FPS. Indicar de qué se calcula (media, pared total de la serie…).
6. **Flips ambiguos.** `flip_001` designa capturas distintas (nave en las primeras filas, película en `run-20261122-movie`). Nombrar siempre el run junto al número de flip.
7. **Reproducción.** Depende de capturas que no se publican. Al menos habría que dar el SHA-256 de cada `.me1cap`, para que quien tenga capturas propias pueda confirmar que la entrada es la misma.
8. **Falta un resumen al principio.** Añadir el estado actual (2–5 FPS en consola), los bloqueos abiertos y un presupuesto de tiempo por fase frente a los 16,7 ms que exigen 60 FPS.

## Orden de trabajo sugerido

1. Punto 8 (clave de la caché de shaders gráficos): cambio pequeño, ya hecho antes para compute. Probablemente reduce mucho la CPU por fotograma en consola y gran parte del crecimiento de memoria.
2. Punto 1 (guarda GCN y hash en `detail`): cambio pequeño que desbloquea la película.
3. Punto 3 (medición de memoria por job): confirma si el punto 8 era la fuga y, si no, encuentra la que queda.
4. Punto 6 (procedencia del traductor): barato y elimina una variable de todas las comparaciones PC/Switch.
5. Punto 5 (perfil y desacoplamiento): el único camino realista hacia los 60 FPS.
6. Puntos 2, 4 y 7 y las correcciones del documento, en paralelo.

Los puntos 1–7 hacen que el candidato actual funcione. No llevan a 60 FPS. Para eso hace falta cambiar la arquitectura, como se explica en la sección siguiente.

## Estrategia para 60 FPS: comparación con otros proyectos

Revisión del 22 de noviembre de 2026 de los proyectos que cita el repositorio (`README.md`, `docs/reuse-policy.md`, comentarios del código) y del driver. Las fuentes están al final. Lo que viene de documentación ajena se marca como tal; lo que viene de este repositorio está comprobado en `9ca95d7`.

### Por qué parchear el camino actual no converge

Hay tres techos estructurales. Mientras sigan ahí, cada mejora de un 5 % sobre el replay se queda en 2–5 FPS.

**1. Todo el guest corre en un solo núcleo.** Los hilos del juego son fibras cooperativas sobre un único hilo host: «Guest threads are cooperative fibers on one host thread (lift_threads.c)» (`runtime/switch/source/lift_equeue.c:16`). El hilo de juego, el hilo de render de UE3, la carga asíncrona, Bink y el audio se reparten un solo Cortex-A78 a ~1 GHz. El presupuesto del propio proyecto (`docs/03-goal-60fps.md`) cuenta con 8 núcleos y dice que «la restricción real» es la CPU.
- LostOdysseyRecomp, el otro port por recompilación estática a Switch 2 con OunceVK, usa un `std::thread` host por cada hilo guest (`docs/notes/cpu-performance-optimization-guide.md`).
- El lifter ya emite `LDAPR`/`STLR` (`PROGRESS.md`, recuento de `out/lift/code_*.s`), así que la semántica TSO de x86 ya está cubierta en el código traducido. Lo que falta es un HLE seguro entre hilos (locks, semáforos, equeue, VideoOut, FIOS) y sustituir el planificador.

**2. El renderer es un replay, no un renderer en tiempo real.** Cada flip se convierte en un job. Se reanaliza el PM4, se reconstruye el estado, se suben las texturas, se renderiza, y el guest espera bloqueado (`lift_render_job.c:251` y `gfx_run_call`). Todos los renderers de referencia hacen otra cosa: un command processor persistente en su propio hilo que consume el ring de forma continua, cachés persistentes de buffers, texturas y render targets invalidadas por cambios en memoria guest, y varios frames en vuelo.
- shadPS4: `Liverpool::Liverpool()` arranca `process_thread = std::jthread{...}` (`src/video_core/amdgpu/liverpool.cpp:71`), con `buffer_cache/`, `texture_cache/` y `page_manager.cpp`.
- LostOdysseyRecomp: `CommandProcessor::WorkerMain` en su propio hilo, con `kGpuSlots = 2` frames en vuelo.
- Xenon-Recomp: hilo de command processor, hilo de backend y workers de compilación de shaders.
- El propio `docs/03-goal-60fps.md` lo pedía: «el command processor en su propio hilo desde el principio (decisión de diseño en E4, no un parche posterior)». La implementación actual se apartó de su diseño.

**3. Los shaders se traducen en consola.** Hoy, además, se retraducen en cada fotograma por la clave de la caché (punto 8). El traductor GCN→SPIR-V corre en Switch, compite por memoria (el `bad_alloc` del flip 1059 salta traduciendo `VS[0]`) y puede producir una salida distinta de la de PC (el rechazo `ps_hash`). LostOdysseyRecomp no compila shaders en consola. Publica un paquete de SPIR-V precompilado en PC (`shaders/portable_vk.lospv`), indexado por etapa y hash del microcódigo guest, más un corpus de pipelines (`pipelines_corpus.bin`) y un `VkPipelineCache` persistente (`pipeline_cache_vk.bin`). En el arranque prepara todas las pipelines conocidas (`LO_PIPELINE_PREBUILD=all`).

Un dato de Xenon-Recomp, que emula el ring PM4 con hilos separados y aun así no llega a velocidad completa: «The GPU sits mostly idle. The cost is CPU-side command processing plus shader compiles the first time each shader is used». El coste está en la CPU, y es lo que hay que presupuestar.

### Qué dice cada referencia

| Proyecto | Qué aporta | Fiabilidad |
| --- | --- | --- |
| [LostOdysseyRecomp](https://github.com/Jorsall1/LostOdysseyRecomp) (rama `switch2-ouncevk`) | Recompilación estática (Xbox 360) en Switch 2 con OunceVK. El README dice 60 FPS en campo, 52–59 en la ciudad más cargada (con resolución dinámica) y 51–57 a 1080p fijo, en modo portátil. Shaders precompilados en PC, corpus de pipelines, caché de pipelines, un hilo host por hilo guest, dos frames en vuelo y resolución dinámica como último recurso. Guest en un único bloque de heap (`memalign` de 4 GiB, `heap_backend_fix.txt`). | Cifras del README, sin logs ni fechas. Parte de `docs/SWITCH*.md` describe Switch 1 (deko3d). Las notas de rendimiento detalladas son de PC y Android. |
| [shadPS4](https://github.com/shadps4-emu/shadPS4) (copia local `C:\src\shadPS4`, `9ac8b23`) | Implementación completa en tiempo real de la GPU de PS4 sobre Vulkan: command processor en su propio hilo, cachés de buffers y texturas, seguimiento de páginas, caché de pipelines. Este repo ya reutiliza su `shader_recompiler`, `liverpool_to_vk` y el tiling. | Código verificado en local. |
| [OunceVK](https://github.com/ouncebrew/ouncevk) | Fork de Mesa NVK. Vulkan 1.4, `KHR_buffer_device_address`, `EXT_descriptor_indexing`, `KHR_dynamic_rendering`, `KHR_timeline_semaphore`, `EXT_graphics_pipeline_library`, `EXT_shader_object`. **No** anuncia `VK_EXT_external_memory_host`. Una sola cola de gráficos+compute; quizá una familia de transferencia aparte (no verificado). | Leído en el código del driver; las tablas de heaps y colas, en un resumen parcial del fichero. |
| [Xenon-Recomp](https://github.com/nimauria/Xenon-Recomp) | Emula PM4 con hilos separados y caché persistente de shaders y pipelines. No llega a velocidad completa; el cuello de botella está en la CPU. | README. |
| [OpenBLOPS-NX](https://github.com/HDErick/OpenBLOPS-NX) | DXVK sobre Mesa NVK en Switch. Exige modo aplicación («The applet has too little memory for the game»). No publica FPS. | README. |
| [ounce-devkit](https://github.com/ouncebrew/ounce-devkit) | Solo un ejemplo de Vulkan (`vulkan-clear`, `FIFO`). No documenta memoria ni rendimiento. | README y ejemplo. |

### Hallazgos sobre el driver que cambian el diseño

1. **La memoria de Vulkan sale del heap del proceso.** El backend de Switch registra páginas del propio heap del proceso con el servicio de GPU (`nvkmd_nvgpu_native_backing.c`: exige `MemType_Heap` con permisos RW). Las reservas de Vulkan y `malloc` compiten por el mismo heap de unos 9,3 GB. Esto refuerza el punto 3 de esta auditoría: hay que medir juntos `mallinfo` y las reservas de Vulkan.
2. **La «arena de 64 MiB» (decisión #103) es un segmento, no el techo total.** *Corrección:* el equipo comprobó en el driver instalado (OunceVK `20261117.1`) que el segmento primario mide 64 MiB (decisión #232). Yo había mirado la rama `main` del driver. Aun así, no es el límite total de la memoria Vulkan:
   - El fallo de #103 ocurrió con el cursor en 0x2060000 de 0x4000000 (32 MiB de 64) y con la arena retirada tras un device lost. No se agotó.
   - En combo4 el upload pool llegó a su tope software de 96 MiB (#125: «upload pool exhausted» es una excepción nuestra). Es decir, se reservaron más de 64 MiB.
   - LostOdysseyRecomp reserva de forma fija 96 + 128 + 512 MiB con el mismo driver (#99).
   - En el código del driver la arena genérica crece hasta 4 GiB (`nvk_mem_arena.h`).
   
   Conviene una prueba en consola que reserve bloques de cada tipo de memoria hasta fallar y registre los heaps. Si hay margen, los topes que saltan draws (#119, #125) sobran.
3. **Importar la arena guest sin copias es viable con un parche pequeño al driver.** OunceVK tiene una ruta interna, `nvkmd_nvgpu_native_backing_import()`, que registra con la GPU un tramo de heap existente (alineado a 4 KiB, RW, por debajo de 2^39), aunque no la expone como `VK_EXT_external_memory_host`. La arena guest es un bloque de `malloc`, es decir, heap. Exponer esa ruta permitiría a la GPU leer texturas y buffers directamente de la memoria guest y eliminaría las copias de unos 57 MB por fotograma.
   - Advertencias del propio código: «Only heap memory has been tested» y las reglas de fijado de memoria (SVC 0x81) en Switch 2 «are not known».
   - Falta verificar la coherencia de caché entre CPU y GPU para memoria importada como `cpu_cached`.
4. **Una sola cola de gráficos.** No hay compute asíncrono. El compute de la película y el detile comparten cola con el render, y hay que presupuestarlos dentro del frame.
5. **Fallo conocido del driver:** `vkCmdClearAttachments` con más de unos 2.730 rectángulos desborda un bloque de comandos de 64 KiB y produce un error PBDMA y `VK_ERROR_DEVICE_LOST` ([ouncevk#2](https://github.com/ouncebrew/ouncevk/issues/2), abierto por el autor de LostOdysseyRecomp). Solución temporal: como máximo 80 rectángulos por llamada. El volcado de error de canal que ya usa este repo (`GFX_GPU_CHANNEL_ERROR info32=32`) lo identificaría.

### Arquitectura objetivo

| Componente | Hoy | Objetivo | Referencia |
| --- | --- | --- | --- |
| Hilos guest | Fibras cooperativas en un núcleo | Un hilo host por hilo guest, con afinidad; HLE seguro entre hilos | LostOdysseyRecomp |
| Command processor | Job síncrono por flip; el guest espera | Hilo propio que consume el ring de forma continua; el guest solo encola | shadPS4 `Liverpool`, LostOdysseyRecomp `CommandProcessor` |
| Frames en vuelo | 0 (espera completa) | 2, con timeline semaphores | LostOdysseyRecomp `kGpuSlots = 2` |
| Shaders | Traducción GCN→SPIR-V en consola | Paquete SPIR-V precompilado en PC, indexado por hash GCN; la consola solo carga | LostOdysseyRecomp `portable_vk.lospv` |
| Pipelines | Caché por dispositivo (`532103f`, fuera del candidato) | Corpus de pipelines por escena, preconstrucción en el arranque, `VkPipelineCache` en SD, enlace rápido con `EXT_graphics_pipeline_library` | LostOdysseyRecomp; OunceVK lo soporta |
| Memoria guest → GPU | Copia por job (unos 57 MB), detile por job | Importar la arena una vez; cachés invalidadas por cambio; detile en compute solo de lo que cambia | Ruta interna de OunceVK; shadPS4 `buffer_cache`/`texture_cache` |
| Detección de cambios | Validación de texturas por job (`78ed05d`) | Protección de páginas si Horizon y kaiHEN lo permiten; si no, comparación muestreada como LostOdysseyRecomp (`SampledContent`) | shadPS4 `page_manager.cpp`; LostOdysseyRecomp |
| Último recurso | — | Resolución dinámica | LostOdysseyRecomp |

**Recomendación sobre el renderer:** adoptar el `video_core` de shadPS4 (Liverpool, `renderer_vulkan`, `buffer_cache`, `texture_cache`) como backend en vivo, y dejar `me1_replay` como herramienta de pruebas en PC.
- La licencia lo permite: GPL-2.0-or-later, compatible según `docs/reuse-policy.md`.
- El proyecto ya toma piezas sueltas de shadPS4 y descartó el resto porque «depende de `Vulkan::Instance/Scheduler/Runtime/StreamBuffer`» (`PROGRESS.md:1437`). Esa dependencia es precisamente la infraestructura en tiempo real que le falta al replay.
- Las extensiones que shadPS4 exige como obligatorias son `KHR_swapchain`, `KHR_push_descriptor`, `EXT_vertex_attribute_divisor` y `EXT_robustness2` (`src/video_core/renderer_vulkan/vk_instance.cpp:258-266`). NVK las soporta en general; hay que confirmarlo en OunceVK con el `vkdiag` que ya tiene el repo.
- Coste de integración:
  - shadPS4 trata las direcciones guest como punteros host. Aquí son `guest + offset` (`x28`). Hay que traducir cada acceso, o colocar la arena para que el desplazamiento sea fijo.
  - El seguimiento de páginas usa `userfaultfd` o señales con `mprotect` (`page_manager.cpp`). En Horizon necesitaría `svcSetMemoryPermission` y un manejador de excepciones (el repo ya instala uno en `crash_report.c`). Hay que verificar que kaiHEN no lo enmascare: según LostOdysseyRecomp, «A masked svc\* on Horizon does not return an error result - the kernel kills the process». Si está enmascarado, usar comparación muestreada.

**Alternativa no evaluada:** sustituir el RHI GNM de UE3 por un RHI Vulkan nativo, enganchando las funciones del motor en el código recompilado en vez de emular PM4. Es el enfoque de los ports de PC que alcanzan velocidad completa por encima de 60 FPS. Exige identificar el RHI en el binario y no lo he analizado; lo dejo solo como opción.

### Plan para salir de los 5 FPS sin parchear paso a paso

**Fase 0, medir los techos por separado (1–2 días).** Esto decide el orden de todo lo demás.
- **Techo de CPU del guest:** en consola, con DIAG OFF y el sink devolviendo inmediatamente (sin renderizar), medir el tiempo del guest entre flips en el menú y en la nave. Si pasa de 16,7 ms, el único camino a 60 FPS es el multihilo, haga lo que haga el renderer.
- **Techo del renderer:** en PC, perfilar `flip_2268` y una escena 3D, y obtener el desglose por fase de los 375 ms de CPU.
- **Memoria:** pendiente de `mallinfo` y de las reservas de Vulkan por job (punto 3).

**Fase 1, desacoplar.** Command processor en su propio hilo y dos frames en vuelo. El guest deja de bloquearse: si el renderer no llega, se descartan frames en lugar de frenar el juego. Con esto la cadencia del guest sube hasta su techo de CPU aunque el renderer siga siendo lento, y cada mejora posterior se nota.

**Fase 2, shaders y pipelines fuera de la consola.** Recoger en PC y QEMU todos los shaders GCN de las capturas y tours, traducirlos en PC y publicar el paquete SPIR-V y el corpus de pipelines. En consola, cargar, preconstruir y persistir el `VkPipelineCache`. Esto también hace innecesaria la guarda `ps_hash` y elimina el `bad_alloc` de traducción.

**Fase 3, renderer en tiempo real.** Integrar `video_core` de shadPS4 (o reescribir el replay con sus mismos principios) y, en paralelo, el parche a OunceVK para importar la arena.

**Fase 4, multihilo del guest,** si la fase 0 lo confirma como techo. Si el techo de CPU pasa de 16,7 ms, esta fase va antes que la 3.

**Fase 5, ajuste.** Resolución dinámica y optimizaciones del lifter. Criterios de aceptación según `docs/03-goal-60fps.md` (60 FPS en Eden Prime, Ciudadela y Mako, con ≤ 1 % de frames por encima de 16,6 ms).

**Qué dejar de hacer:** las microoptimizaciones del camino de replay (las filas de la tabla de rendimiento con mejoras del 2–5 %). Solo los puntos 1, 3 y 8 de esta auditoría merecen hacerse ya, porque son baratos y desbloquean las pruebas en consola mientras se hacen las fases 0 y 1.

### Fuentes

- LostOdysseyRecomp: [README](https://github.com/Jorsall1/LostOdysseyRecomp), [`heap_backend_fix.txt`](https://github.com/Jorsall1/LostOdysseyRecomp/blob/switch2-ouncevk/heap_backend_fix.txt), [`docs/notes/pipeline-first-use-stalls.md`](https://github.com/Jorsall1/LostOdysseyRecomp/blob/switch2-ouncevk/docs/notes/pipeline-first-use-stalls.md), [`docs/notes/cpu-performance-optimization-guide.md`](https://github.com/Jorsall1/LostOdysseyRecomp/blob/switch2-ouncevk/docs/notes/cpu-performance-optimization-guide.md), [`docs/PORTABLE_SHADER_PACK.md`](https://github.com/Jorsall1/LostOdysseyRecomp/blob/switch2-ouncevk/docs/PORTABLE_SHADER_PACK.md).
- OunceVK: [`switch2/README.md`](https://github.com/ouncebrew/ouncevk/blob/main/switch2/README.md), [`nvk_physical_device.c`](https://github.com/ouncebrew/ouncevk/blob/main/src/nouveau/vulkan/nvk_physical_device.c), [`nvk_mem_arena.h`](https://github.com/ouncebrew/ouncevk/blob/main/src/nouveau/vulkan/nvk_mem_arena.h), [`nvkmd_nvgpu_native_backing.c`](https://github.com/ouncebrew/ouncevk/blob/main/src/nouveau/vulkan/nvkmd/nvgpu/nvkmd_nvgpu_native_backing.c), [`nvkmd_nvgpu_native_mem.c`](https://github.com/ouncebrew/ouncevk/blob/main/src/nouveau/vulkan/nvkmd/nvgpu/nvkmd_nvgpu_native_mem.c), [issue #2](https://github.com/ouncebrew/ouncevk/issues/2).
- ounce-devkit: [README](https://github.com/ouncebrew/ounce-devkit), [`examples/vulkan-clear`](https://github.com/ouncebrew/ounce-devkit/tree/main/examples/vulkan-clear), [issue #2](https://github.com/ouncebrew/ounce-devkit/issues/2).
- Xenon-Recomp: [README](https://github.com/nimauria/Xenon-Recomp).
- OpenBLOPS-NX: [`README-SWITCH.md`](https://github.com/HDErick/OpenBLOPS-NX/blob/main/README-SWITCH.md).
- shadPS4: copia local `C:\src\shadPS4` (`9ac8b23`): `src/video_core/amdgpu/liverpool.cpp`, `src/video_core/page_manager.cpp`, `src/video_core/renderer_vulkan/vk_instance.cpp`.


## Seguimiento de implementación

La medicion corregida conserva la captura precargada, cuatro calentamientos y 24 jobs. Los readbacks y PPM de verificacion se ejecutan fuera del tiempo medido. CPU usa GetThreadTimes del hilo de render con cuantizacion observada de 15,625 ms. La pared de espera incluye planificacion y GPU. Los datos PC actuales y los anteriores tienen alcances diferentes. Las afirmaciones de rendimiento en consola y sobre fases pequenas requieren ese contexto.


Corte del 22 de noviembre de 2026. Los cambios de implementación citados pertenecen a la rama local e1/job-memory. La rama de revisión conserva el código del candidato 9ca95d7. El texto anterior conserva íntegra la auditoría recibida. Las comprobaciones de banco y la integración local figuran con su alcance. La validación en consola se registra por separado en cada pendiente.

| Punto | Recomendación o subpunto | Estado | Responsable | Evidencia | Commit | Validación pendiente |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | Película: identificar el PS por su código GCN, no por el SPIR-V traducido | Integrado local, consola pendiente | E1/E2 | out/movie-arch-compare/RESULT.txt; PROGRESS.md | 1997970, e579b73 | Confirmar GPU en consola |
| R1.1 | Comparar el hash de los bytes GCN de entrada (`b2d220f547fa3aad9700d30ac1a8e012d63f2e9c02dae18b1539afd57aa9c554`, ya verificado en PC). | Integrado local, consola pendiente | E1/E2 | out/movie-arch-compare/RESULT.txt; PROGRESS.md | 1997970, e579b73 | Confirmar GPU en consola |
| R1.2 | Mantener las comprobaciones de recursos, bindings 0–4, imágenes y salidas de compute que vienen después. Son las que garantizan que el conversor es aplicable. | Integrado local, consola pendiente | E1/E2 | out/movie-arch-compare/RESULT.txt; PROGRESS.md | 1997970, e579b73 | Confirmar GPU en consola |
| R1.3 | Mientras se valida, guardar en `detail` los primeros 64 bits del hash obtenido. El siguiente run en consola diría directamente qué salió, sin otra sonda. | Integrado local, consola pendiente | E1/E2 | out/movie-arch-compare/RESULT.txt; PROGRESS.md | 1997970, e579b73 | Confirmar GPU en consola |
| R1.4 | Validación propuesta en el propio informe: ocho hashes de imagen más controles negativos (PS alterado, bindings permutados). | Integrado local, consola pendiente | E1/E2 | out/movie-arch-compare/RESULT.txt; PROGRESS.md | 1997970, e579b73 | Confirmar GPU en consola |
| R2 | Película: no recrear el conversor en cada fotograma | Pendiente de implementación | E1 | Revisión E2, decisión 230 | — | Persistencia, errores, recreación, tiempo y memoria |
| R3 | Memoria: buscar quién agota el heap | Integrado y validado en banco, consola pendiente | E1 | out/job-memory-check; out/guest-ceiling-check/libounce-test.txt | 4d5d56d, ce07d86 | Pendiente y propietarios con el juego en consola |
| R3.1 | Registrar cada N jobs (por ejemplo, cada 16) la memoria viva por propietario y el total reservado en Vulkan (contando `vkAllocateMemory` y `vkFreeMemory`, o con `VkAllocationCallbacks`). *Corrección:* `mallinfo` no sirve, porque devuelve ceros en la libounce usada (decisión #228). El equipo ya conserva memoria por propietario en `4d5d56d`. | Integrado y validado en banco, consola pendiente | E1 | out/job-memory-check; out/guest-ceiling-check/libounce-test.txt | 4d5d56d, ce07d86 | Pendiente y propietarios con el juego en consola |
| R3.2 | Mirar la pendiente. Si crece de forma lineal es una fuga, y hay que aislar qué componente la tiene: caché de imágenes de compute, caché de texturas, staging, `ShaderCache`, recursos por job o driver. | Integrado y validado en banco, consola pendiente | E1 | out/job-memory-check; out/guest-ceiling-check/libounce-test.txt | 4d5d56d, ce07d86 | Pendiente y propietarios con el juego en consola |
| R3.3 | Corregir la instrumentación existente: | Integrado y validado en banco, consola pendiente | E1 | out/job-memory-check; out/guest-ceiling-check/libounce-test.txt | 4d5d56d, ce07d86 | Pendiente y propietarios con el juego en consola |
| R4 | La pantalla blanca «bloqueada» probablemente es el backoff del renderer | Pendiente de implementación | E1 | Auditoría, punto 4 | — | Overlay y primer error con backoff en consola |
| R5 | Rendimiento: desacoplar el render y medir dónde se va el tiempo | Parcial local, banco corregido y validado en PC | E1/E2 | out/upload-batch-check/REPORT.txt y results.txt | ce07d86, e3b883e | Cola con memoria estable, escena 3D interactiva y consola |
| R5.1 | Perfilar en PC (ETW, VTune, Tracy o similar) un fotograma de `flip_2268` y obtener el desglose de los 375 ms de CPU por función o fase. Mi sospecha son las copias de unos 57 MB por fotograma y el detile, pero falta el dato. | Medicion local verificada de dos menus | E1/E2 | out/upload-batch-check/phases.csv y results.json | e3b883e | Medicion en consola y escena 3D interactiva |
| R5.2 | En Switch la memoria es unificada: estudiar dar a la GPU la arena guest (o la región de memoria directa `0x40000000..0xE0000000`) directamente, con detile en compute, en lugar de copiar por job. OunceVK no anuncia `VK_EXT_external_memory_host`, pero tiene una ruta interna de importación (ver «Estrategia para 60 FPS», punto 4). | Pendiente de implementacion | E1/E2 | Decision 232 y auditoria | — | Capacidades reales, coherencia y rango pequeno |
| R5.3 | Desacoplar el render del guest con una cola de jobs. Esto exige resolver la validez de la memoria guest referenciada (copia al encolar, o sincronización con las escrituras del guest). | Pendiente de implementacion | E1/E2 | Plan de fases y decision 231 | — | Dos slots, memoria estable, orden y compute de descartes |
| R5.4 | El parser único (`db0b73f`) sigue fuera del candidato: hoy el PM4 se analiza dos veces por job (sondeo en `gfx_thread` y análisis completo en `render`). | Dos analisis presentes y medidos en el banco | E1/E2 | Clasificador compartido y WORK_PHASE pm4_parse | e3b883e | Integrar parser unico y repetir verificacion |
| R6 | Controlar la versión del traductor que se enlaza en Switch | Build local validado, consola pendiente | E1 | out/translator-local-check/header-check.json; mapa e ID locales | 02b7365 | Registrar ID al arrancar y validación en consola |
| R6.1 | Las tres copias locales de `runtime/switch/build-gcnlib/libgcn_recompiler.a` (en el repo principal, `out/wt-gfx` y `out/wt-yield-nro`) son idénticas (SHA-256 `e3900439…`). La más antigua es del 20-nov y la más reciente del 21-nov a las 07:49. Todas son anteriores a `f820235` (21-nov, 21:06), que añade al traductor `S_ORN2/NOR/XNOR_B32`, `S_*_SAVEEXEC_B64` y `S_CMOV_B32`. No hay ninguna copia más reciente en `V:`. | Build local validado, consola pendiente | E1 | out/translator-local-check/header-check.json; mapa e ID locales | 02b7365 | Registrar ID al arrancar y validación en consola |
| R6.2 | `PROGRESS.md` registra las compilaciones con `GCNLIB_DIR=<build-gcnlib>`, sin indicar de qué revisión sale la librería. | Build local validado, consola pendiente | E1 | out/translator-local-check/header-check.json; mapa e ID locales | 02b7365 | Registrar ID al arrancar y validación en consola |
| R6.3 | La regla de `runtime/switch/Makefile.gcnlib` solo depende de cada `.cpp`. Si cambia una cabecera, los objetos no se recompilan. | Build local validado, consola pendiente | E1 | out/translator-local-check/header-check.json; mapa e ID locales | 02b7365 | Registrar ID al arrancar y validación en consola |
| R6.4 | `Makefile.gcnlib` reutiliza `out/shadps4_shader-build/gcn_build_id.h`, del 19-nov a las 00:54. | Build local validado, consola pendiente | E1 | out/translator-local-check/header-check.json; mapa e ID locales | 02b7365 | Registrar ID al arrancar y validación en consola |
| R6.5 | Compilar la librería en el mismo proceso que el NRO, desde el mismo árbol. | Build local validado, consola pendiente | E1 | out/translator-local-check/header-check.json; mapa e ID locales | 02b7365 | Registrar ID al arrancar y validación en consola |
| R6.6 | Añadir dependencias de cabeceras (`-MMD -MP` e `-include $(OBJS:.o=.d)`). | Build local validado, consola pendiente | E1 | out/translator-local-check/header-check.json; mapa e ID locales | 02b7365 | Registrar ID al arrancar y validación en consola |
| R6.7 | Generar `gcn_build_id.h` en el propio build de Switch. | Build local validado, consola pendiente | E1 | out/translator-local-check/header-check.json; mapa e ID locales | 02b7365 | Registrar ID al arrancar y validación en consola |
| R6.8 | Incluir en el NRO el hash de las fuentes del traductor y registrarlo al arrancar. | Build local validado, consola pendiente | E1 | out/translator-local-check/header-check.json; mapa e ID locales | 02b7365 | Registrar ID al arrancar y validación en consola |
| R8 | La caché de shaders gráficos falla en cada fotograma y nunca libera | Integrado local y validado en PC, consola pendiente | E1 | out/graphics-cache-check/results.txt, targets-final.txt y candidate-final | e81cc46 | Controles de descriptores con user_data intacto, GCN modificado en misma direccion y consola |
| R8.1 | Usar como clave el hash del código GCN más el runtime info, igual que en `00fc988` para compute. | Integrado local y validado en PC, consola pendiente | E1 | out/graphics-cache-check/results.txt, targets-final.txt y candidate-final | e81cc46 | Controles de descriptores con user_data intacto, GCN modificado en misma direccion y consola |
| R8.2 | Validar que el SPIR-V y los bindings coinciden con `user_data` distinto (ocho hashes de imagen y los 12 targets de 1686 y 2268). | Integrado local y validado en PC, consola pendiente | E1 | out/graphics-cache-check/results.txt, targets-final.txt y candidate-final | e81cc46 | Controles de descriptores con user_data intacto, GCN modificado en misma direccion y consola |
| R8.3 | Añadir un límite o una expulsión LRU a `ShaderCache`. | Integrado local y validado en PC, consola pendiente | E1 | out/graphics-cache-check/results.txt, targets-final.txt y candidate-final | e81cc46 | Medir tiempo y pendiente de memoria del juego en consola |
| R8.4 | En el banco de PC, alternar flips distintos de la misma pantalla (1700, 2500, 4000), no repetir uno solo. | Integrado local y validado en PC, consola pendiente | E1 | out/graphics-cache-check/results.txt, targets-final.txt y candidate-final | e81cc46 | Medir tiempo y pendiente de memoria del juego en consola |
| R7 | Shepard invisible | Sonda validada aislada, integración pausada | E1 | out/shepard-contour-check/check-strict.txt | 15dfe85 | Resolver integración y capturar selector en consola |
| D1 | Codificación. | Pendiente de cotejo completo | E1 | Informe review/me1-ui-9ca95d7, 3886507 | 3886507 (referencia) | Verificar corrección en informe publicado y evidencias |
| D2 | Hashes que no están en el árbol probado. | Pendiente de cotejo completo | E1 | Informe review/me1-ui-9ca95d7, 3886507 | 3886507 (referencia) | Verificar corrección en informe publicado y evidencias |
| D3 | Commits de la rama de revisión. | Pendiente de cotejo completo | E1 | Informe review/me1-ui-9ca95d7, 3886507 | 3886507 (referencia) | Verificar corrección en informe publicado y evidencias |
| D4 | Cifra contradictoria. | Pendiente de cotejo completo | E1 | Informe review/me1-ui-9ca95d7, 3886507 | 3886507 (referencia) | Verificar corrección en informe publicado y evidencias |
| D5 | Cadencia que no cuadra. | Pendiente de cotejo completo | E1 | Informe review/me1-ui-9ca95d7, 3886507 | 3886507 (referencia) | Verificar corrección en informe publicado y evidencias |
| D6 | Flips ambiguos. | Pendiente de cotejo completo | E1 | Informe review/me1-ui-9ca95d7, 3886507 | 3886507 (referencia) | Verificar corrección en informe publicado y evidencias |
| D7 | Reproducción. | Pendiente de cotejo completo | E1 | Informe review/me1-ui-9ca95d7, 3886507 | 3886507 (referencia) | Verificar corrección en informe publicado y evidencias |
| D8 | Falta un resumen al principio. | Pendiente de cotejo completo | E1 | Informe review/me1-ui-9ca95d7, 3886507 | 3886507 (referencia) | Verificar corrección en informe publicado y evidencias |
| F0 | Techos guest, renderer y memoria | Parcial local, ambos bancos implementados | E1/E2 | PROGRESS.md y out/upload-batch-check | ce07d86, e3b883e | Guest en consola y escena 3D interactiva |
| F0.1 | Sink inmediato, DIAG OFF e intervalos | Implementado y validado en banco | E1 | PROGRESS.md; auditoría ampliada | ce07d86 | Menú y nave en consola |
| F0.2 | Perfil flip_2268 y escena 3D | Banco precargado y 24 jobs medidos en PC | E1/E2 | out/upload-batch-check/REPORT.txt, phases.csv y results.txt | e3b883e | Escena 3D interactiva y consola |
| F0.3 | Memoria por propietario | Implementado y validado en banco | E1 | PROGRESS.md; auditoría ampliada | 4d5d56d | Medir pendiente entre jobs del juego |
| F1 | Command processor y dos slots | Pendiente | E1 | PROGRESS.md; auditoría ampliada | — | Memoria referenciada estable, orden, compute de descartes, cadencia y píxeles |
| F2 | Shaders y pipelines fuera de consola | Parcial local, consola pendiente | E1 | PROGRESS.md; auditoría ampliada | — | Paquete y tours sin compilación, caché persistente y cobertura |
| F3 | Backend en tiempo real e importación | Pendiente | E1 | PROGRESS.md; auditoría ampliada | — | Cachés, invalidación, coherencia CPU/GPU y tiempo total |
| F4 | Multihilo guest | Pendiente, condicionada al techo | E1 | PROGRESS.md; auditoría ampliada | — | Adelantar si supera 16,7 ms, HLE seguro y equivalencia funcional |
| F5 | Ajuste final | Pendiente | E1 | PROGRESS.md; auditoría ampliada | — | 60 FPS en Eden Prime, Ciudadela y Mako y ≤1 % por encima de 16,6 ms |
| F1.1 | Preservar datos guest hasta su consumo, orden y efectos compute de descartes | Pendiente | E1 | Auditoria, fase 1 | — | Pruebas de carreras, orden, hashes y presion de memoria |
| F2.1 | Recoger corpus GCN y traducirlo fuera de consola | Productor ABI Switch y resolvedor nativo validados en hosrun; graficos pendientes | E1 | docs/shader-package.md; out/pipeline-cache-check/native-package | bbd8e41, 8d3a24f | Verificar imagenes y cero traducciones en Switch; ampliar tours |
| F2.2 | Preconstruir pipelines y persistir VkPipelineCache | Parcial: objetos por dispositivo y persistencia probados en PC; preconstruccion pendiente | E1 | docs/pipeline-cache.md; out/pipeline-cache-check | bbd8e41, 8d3a24f | Validar OunceVK/SD y corpus de pipelines para arranque |
| F2.2a | Reutilizar objetos por dispositivo y respetar sus vidas utiles | Validado PC: 64 objetos, cero creaciones calientes y memoria liberada al recrear | E1 | results.json; faults-final.txt; final-frames-checked.txt | bbd8e41 | Medir creaciones y memoria en Switch |
| F2.2b | Persistir con identidad, integridad, limites y recuperacion | Validado PC: 19 controles, reemplazo y archivo caliente; consola pendiente | E1 | docs/pipeline-cache.md; faults-final.txt; ram-counters.txt | bbd8e41 | Comprobar carga/guardado real en SD y UUIDs OunceVK |
| F2.1a | Producir blobs con la ABI del destino | 112 variantes AArch64 producidas y resueltas sin traducir al verificar | E1 | native-package/sdmc/producer.txt; manifest.json | bbd8e41 | Validacion grafica en consola, sin exigir el mismo paquete PC |
| F3.1 | Consultar capacidades reales e importar un rango pequeno | Pendiente | E1 | Decision 232, OunceVK 20261117.1 | — | Coherencia CPU/GPU y coste con presupuesto de uploads |
| F3.2 | Integrar Liverpool, Rasterizer, Scheduler/Runtime y caches | Revision independiente: regresiones PC acotadas; contratos genericos pendientes | E1 | Auditoria, fase 3 y decision 232 | — | Backend persistente, invalidacion y tiempo total |
| DRV1 | Medir reservas host y Vulkan en el heap compartido | Parcial local | E1 | 4d5d56d, decision 228 | 4d5d56d | Pendiente del juego, evitar sumar respaldos compartidos |
| DRV2 | Sondear limites por tipo y revisar topes con evidencia | Pendiente | E1 | Auditoria actualizada, decision 232 | — | Banco en consola, mantener presupuesto hasta medir |
| DRV3 | Exponer importacion guest y verificar coherencia cpu_cached | Pendiente | E1 | Decision 232 | — | Capacidades reales y prueba de rango pequeno antes del driver |
| DRV4 | Presupuestar compute y detile en la cola grafica | Pendiente | E1/E2 | Auditoria, hallazgos del driver | — | Tiempos CPU y GPU por fase |
| DRV5 | Limitar ClearAttachments y controlar PBDMA/device lost | Pendiente de cotejo | E1 | Auditoria, ouncevk numero 2 | — | Revisar llamadas y reproducir limite en banco |
| BACK0 | Adoptar video_core de shadPS4 como backend en vivo | Corte compute offscreen ejecutado PC; backend vivo pendiente | E1 | Decisiones 231 y 232 | — | Primer bloque Liverpool/Rasterizer/Scheduler/Runtime y caches |
| BACK1 | Licencia compatible y reutilizacion de infraestructura | Revisado en auditoria | Investigador | docs/reuse-policy.md; auditoria | — | Cotejar dependencias del bloque integrado |
| BACK2 | Confirmar extensiones obligatorias con vkdiag | Pendiente | E1 | Auditoria, renderer recomendado | — | Consulta en OunceVK instalado |
| BACK3 | Adaptar direcciones host a guest mas offset | Adaptador acotado del banco validado; Core::Memory e indirectos pendientes | E1 | Auditoria, coste de integracion | — | Validez de cada acceso y hashes |
| BACK4 | Validar permisos de pagina y excepciones en Horizon/kaiHEN | Pendiente | E1 | Auditoria, coste de integracion | — | Sondeo pequeno y comparacion muestreada si procede |
| OPT1 | RHI Vulkan nativo de UE3 como alternativa | Sin evaluar, fuera de la implementacion acordada | Orquestador | Auditoria, alternativa no evaluada | — | Analisis y decision antes de cambiar backend |
| ARQ1 | Hilos guest -> Un hilo host por hilo guest, con afinidad; HLE seguro entre hilos | Pendiente, alcance de fases 1-5 | E1 | Auditoria, arquitectura objetivo | — | Validar componente y medir tiempo total |
| ARQ2 | Command processor -> Hilo propio que consume el ring de forma continua; el guest solo encola | Pendiente, alcance de fases 1-5 | E1 | Auditoria, arquitectura objetivo | — | Validar componente y medir tiempo total |
| ARQ3 | Frames en vuelo -> 2, con timeline semaphores | Pendiente, alcance de fases 1-5 | E1 | Auditoria, arquitectura objetivo | — | Validar componente y medir tiempo total |
| ARQ4 | Shaders -> Paquete SPIR-V precompilado en PC, indexado por hash GCN; la consola solo carga | Pendiente, alcance de fases 1-5 | E1 | Auditoria, arquitectura objetivo | — | Validar componente y medir tiempo total |
| ARQ5 | Pipelines -> Corpus de pipelines por escena, preconstrucción en el arranque, `VkPipelineCache` en SD, enlace rápido con `EXT_graphics_pipeline_library` | Pendiente, alcance de fases 1-5 | E1 | Auditoria, arquitectura objetivo | — | Validar componente y medir tiempo total |
| ARQ6 | Memoria guest → GPU -> Importar la arena una vez; cachés invalidadas por cambio; detile en compute solo de lo que cambia | Pendiente, alcance de fases 1-5 | E1 | Auditoria, arquitectura objetivo | — | Validar componente y medir tiempo total |
| ARQ7 | Detección de cambios -> Protección de páginas si Horizon y kaiHEN lo permiten; si no, comparación muestreada como LostOdysseyRecomp (`SampledContent`) | Pendiente, alcance de fases 1-5 | E1 | Auditoria, arquitectura objetivo | — | Validar componente y medir tiempo total |
| ARQ8 | Último recurso -> Resolución dinámica | Pendiente, alcance de fases 1-5 | E1 | Auditoria, arquitectura objetivo | — | Validar componente y medir tiempo total |
| DRV2.1 | Distinguir arena retirada tras device lost de agotamiento | Pendiente de banco en consola | E1 | Auditoria actualizada y decision 232 | — | Prueba pequena y medida, conservar presupuesto actual |
| DRV2.2 | Distinguir tope software de uploads del limite de memoria Vulkan | Presupuesto propio gestionado por lotes y validado en PC | E1 | out/upload-batch-check/results.txt y ram-counters.txt | e3b883e | Limites efectivos por tipo de memoria en consola |
| DRV2.3 | Contrastar reservas del proyecto de referencia con este driver | Pendiente de banco en consola | E1 | Auditoria actualizada y decision 232 | — | Prueba pequena y medida, conservar presupuesto actual |
| DRV2.4 | Comprobar crecimiento de la arena generica en la version instalada | Pendiente de banco en consola | E1 | Auditoria actualizada y decision 232 | — | Prueba pequena y medida, conservar presupuesto actual |
| DRV3.1 | Verificar reglas de fijado y memoria heap importada | Pendiente de banco en consola | E1 | Auditoria actualizada y decision 232 | — | Prueba pequena y medida, conservar presupuesto actual |
| DRV3.2 | Verificar coherencia de memoria cpu_cached entre CPU y GPU | Pendiente de banco en consola | E1 | Auditoria actualizada y decision 232 | — | Prueba pequena y medida, conservar presupuesto actual |
| UP1 | Cortes seguros, liberacion tras espera y reintento del mismo draw | Integrado local y validado en PC | E1 | out/upload-batch-check/results.txt | e3b883e | Consola con la entrega combinada |
| UP2 | Draw mayor que el lote vacio | Fallo explicito validado en PC, sin omision silenciosa | E1 | out/upload-batch-check/oversize-validation.txt | e3b883e | Consola y presupuestos de escenas futuras |
| UP3 | Excepcion durante preparacion y recuperacion del contexto | Validado en PC con la llamada 500 y hash recuperado | E1 | out/upload-batch-check/recovery-validation.txt | e3b883e | Consola bajo presion de memoria |
| UP4 | Contadores en RAM, 64 bits, DIAG OFF y volcado al salir | Validado en AArch64/QEMU | E1 | out/upload-batch-check/ram-counters.txt | e3b883e | Muestra real de consola |
| UP5 | CPU y pared del trabajo real, captura precargada y PPM fuera | Validado en PC, granularidad CPU documentada | E1 | out/upload-batch-check/REPORT.txt y phases.csv | e3b883e | Escena 3D interactiva y consola |
| VK1 | Avisos Vulkan de capacidades y formatos de la base | Pendiente de correccion, cinco clases persisten | E1 | out/upload-batch-check/validation-summary.txt | e3b883e | Corregir con pruebas visuales y de compatibilidad |
| HLE1 | Revisar la cifra historica de 13,6 us entre HLE | Alcance corregido por decision 236 | E1 | Decision 236 | — | Medir el coste del cruce si se necesita presupuestarlo |


### Seguimiento vigente de sustitucion de deuda (decisiones 294-322)

Integra la propuesta de E2 out/e2-debt-reconcile/debt-reconcile.patch, corrige caracteres perdidos y actualiza los estados hasta el corte conocido. E3 prepara el experimento aislado; E1 integra al runtime tras validacion; Investigador valida. Codigo localizado no equivale a sustitucion. Se conservan ambos backends durante la evaluacion; replay y F3.2 son regresiones correlacionadas, no referencia visual definitiva. Retirar cada camino solo tras acreditar correccion, cobertura, estabilidad y consumo en Switch.

| Componente propio | Implementacion reutilizable considerada | Responsable | Evidencia vigente | Pendiente para sustituir |
| --- | --- | --- | --- | --- |
| PM4 parcial y reconstruccion por job | Liverpool de shadPS4 9ac8b23 | E3; E1 integra | 6a9e924/798c8cc: WRITE_DATA PC real sobre memoria no identidad; c0ad00d: WAIT Equal/indirectos inmutables y negativos, validados (#312,317). | Otros paquetes/esperas, ciclos/profundidad, PM4 automodificable, ownership runtime vivo, GPU y Switch. |
| Clasificacion por draws, geometria sustituta y render propio | Liverpool/Rasterizer/Runtime de shadPS4 9ac8b23 | E3; E1 integra | Enlace PC y bancos PM4; F3.2 sigue parcial. | Draws, compute y copias originales, recursos, oraculos/sentinel/negativos; backend completo y Switch no acreditados. |
| Caches propias de buffers, imagenes, targets y compute | BufferCache/TextureCache/PipelineCache y PageManager upstream | E3; E1 integra | Dependencias en out/e2-upstream-adapters/REPORT.md; M1 mide cache actual sin reemplazarla. | Coherencia, alias, recursos, vidas utiles y memoria; adoptar como conjunto. M1 configura/observa la cache existente, no cierra esta deuda. |
| Barreras y vidas utiles especiales por job, render sincrono | Scheduler y sincronizacion video_core 9ac8b23 | E3; E1 integra | Timeline/sync2 anunciados por Switch; no prueban ejecucion backend. | Ownership, orden, esperas, recursos en vuelo y dependencias GPU con negativos. |
| Reconocimientos pelicula/copia y politicas propias shaders/pipelines | shader_recompiler y PipelineCache upstream | E3; E1 integra | Corpus f5 995/112 validado (#308); politica transitoria corregida en3625518, banco vivo/congelado y procedencia0498 completos, pendiente revision integrada. | No acredita GPU ni sustitucion. Probar dispatches/draws originales, especializacion y pipelines reales. |
| Arena BufferCache sparse | BufferCache historico shadPS4 f952ac205b8b31f52e47c37a15e0b22b9558f2aa, buffers por rango y tabla BDA | E3; Investigador valida; E1 integra | Switch sparseBinding=1/sparseResidencyBuffer=0. ea9d1a1 acredita asignador/transferencias Vulkan PC, no BufferCache ni shaders guest (#320). | Adaptar APIs/coherencia/BDA/vida util. GC/readback historicos insuficientes (#318-319); primer banco acotado puede retener recursos. Medir bloques/pico real y presion/retiro; quitar solo SPARSE_RESIDENCY no es fallback valido. |

BACK0/BACK2 y ARQ4/ARQ5 anteriores son estados/propuestas historicos, no sustituciones acreditadas ni mandato de duplicar infraestructura. CAPS consulto Vulkan real en Switch (#309-311); el heap anunciado es capacidad total, no libre. El fallo inicial previo al mapeo no fue diagnosticado por identidad (#304); despues se reprodujo el minimo upstream0x400000 frente a mapeo0 (#312), sin atribuirlo retroactivamente a toda excepcion. No acreditar ring de faults operativo, desreferencia GPU BDA ni memoria no coherente por las transferencias de ea9d1a1.

### Entrega F2.1: herramienta de paquetes (22-nov)

Responsable E1; c?digo `04aa239`. Comandos y contrato en [shader-package.md](shader-package.md).
Estado local: exportaci?n de 112 variantes reales (39 VS, 59 PS, 14 CS), inspecci?n y
verificaci?n completas; AArch64/hosrun conserva byte a byte las 112 variantes con el
archivo reproducible del worktree. La repetici?n de 16 jobs desde un proceso nuevo y sin traducci?n conserva los 16 hashes: `compiles=0 hits=112 misses=0`.
Controles negativos locales: truncamiento, integridad, contrato incompatible, blob interno
corrupto, variantes ausentes y especializaci?n incompatible de una clave existente: pasan,
con cero llamadas al traductor en los fallos de cobertura.
Evidencia: `out/shader-package-check/` (`generate.txt`, `cached.txt`, `verify.txt`,
`hos-full.txt`, `negative.txt`, `specialization.txt`, `switch.txt`).
Cierre local cumplido: 16 hashes coincidentes y contador de traducciones cero. Los 13 targets de 1686 y los 13 de 2268 tambi?n coinciden byte a byte con las referencias anteriores al paquete; evidencia en `targets-validation.txt`.
Pendiente de consola: cargar el paquete con el NRO combinado, verificar cobertura e im?genes
y contador cero. F2 completo sigue abierto: corpus de tours, preconstrucci?n y persistencia
de pipelines (F2.2), y validaci?n gr?fica real en Switch no se dan por ejecutados.


### Rectificaci?n de F2.1 tras revisi?n E2 (22-nov)

El roundtrip de `04aa239` conserva bytes, pero no acredita la interpretaci?n del runtime
ni la selecci?n de variantes. Se retira el alcance de ?carga cruzada validada? de F2.1.
La nueva prueba ejecuta el resolvedor real bajo hosrun con registros y lecturas de memoria
exportados del recorrido de capturas. Recalcula perfil, runtime, direcci?n y user_data;
compara clave, variante elegida, bindings/sharps y flatbuf con PC, sin compilar.
El PS `0x55004400`, `request-14.me1req`, falla en AArch64 por `runtime info`.
Su clave, firmas de recursos y flatbuf coinciden con PC. Evidencia conservada en
`out/shader-package-corrected/hos-explain/sdmc/package-result.txt`.
La representaci?n nativa de RuntimeInfo/HwFragmentRuntimeInfo sigue pendiente de corregir;
la igualdad de tama?o externo no acredita los layouts internos de bitfields y uniones.

Correcciones parciales probadas: hit compute condicionado a compatibilidad; expulsi?n y
contabilidad al reemplazarlo, con vida compartida del handle anterior. El control muta un V#
inline de un CS real sin cambiar la clave (user_data s? cambia): rechaza en modo estricto sin
traducir, compila una variante para el control, restaura estado, compatibilidad y contabilidad.
El control indirecto con user_data intacto sigue pendiente: ese recorrido no lo ejercit?.
Los 23 controles de cantidades internas manipuladas recalculan el SHA-256 exterior y
rechazan con diagn?stico de l?mite antes de reservas de secuencias, mapas y flatbuf.
Logs: `mutation.txt`, `limits.txt` y `id-validation.txt` en el directorio anterior.

El contrato usado es Vulkan sin MSL, igual en PC y Switch. El generador distingue MSL e
incluye las fuentes/cabeceras y el archivo SPIRV-Cross efectivamente enlazado cuando est?
habilitado. La mutaci?n sint?tica de cabecera y biblioteca cambia ese contrato; esto no
valida la ejecuci?n de MSL. F2.2 permanece pausado hasta cerrar el resolvedor AArch64.
No se publica esta correcci?n como paquete portable validado ni se transfiere por FTP.


### Entrega F2.2 y prioridad Switch (decision 253, 22-nov)

Codigo `bbd8e41` y `8d3a24f`; responsable E1. Se adapta `532103f` a los lotes actuales:
pipelines, layouts y descriptor layouts retenidos por dispositivo; los transitorios se
liberan tras esperar el lote. La pelicula y compute guest tambien reutilizan pipelines.
La ruta simple de respaldo sigue por job. No se acredita preconstruccion de todo el juego.
Comandos, limites, claves y cualificacion de memoria en [pipeline-cache.md](pipeline-cache.md).

Cuatro series independientes, con capturas 1686/2268 precargadas, dos jobs frios, cuatro
calentamientos y 24 muestras alternadas sin readbacks. Pasan las 26 imagenes por serie
(12 targets y presentado por pantalla) y la recreacion del contexto. Los 24 jobs calientes
pasan de 2532 creaciones a cero; 64 entradas retienen 866.200 B host comunicados mediante
callbacks y 5632 B contabilizados de claves/entradas. Todos los contextos liberan esas
reservas. Pared mediana: 522,274 / 533,876 / 512,369 / 499,465 ms para referencia, objetos,
archivo ausente y archivo cargado. No se atribuye una mejora consistente del tiempo total
a objetos o persistencia: son series secuenciales, CPU cuantizada y cache global del driver
sin controlar. En el par frio, crear pipelines consumio 122,287 ms sin archivo y 11,088 ms
con archivo; muestra descriptiva de arranque. Rendimiento en Switch pendiente.

Pasan 19 controles de formato/identidad/UUIDs/tamano, E/S, rechazo de driver inyectado,
limite de objetos y limpieza tras error parcial, conservando la imagen. La pelicula
reutiliza nueve pipelines: el primer frame los crea y los siete siguientes no crean ninguno.
Los 16 hashes de referencia coinciden y no se llama al traductor. RAM con DIAG OFF y
contadores superiores a 4 GiB verificados bajo QEMU. El NRO hace checkpoint de persistencia
antes del volcado final, mientras SD sigue montada.

La generacion del paquete ya no depende de compartir la ABI con PC: `produce_switch_shader_package.sh`
compila con el archivo Switch reproducible bajo hosrun. Se generaron las 112 variantes y
se volvio a leer el archivo con 112 consultas compatibles, recursos/flatbuf coincidentes
y cero traducciones en esa verificacion. ME1SPK02 lleva destino ABI comprobado. Archivo
local de 1.842.022 B, SHA-256 `31fc1cc5b32183399a579aeea3e2066ab5decd9bca6bb522bb5dd52215dde8b6`.
Esto acredita produccion y resolucion nativas, no graficos en consola. Se conserva el
fallo antiguo de `request-14` al usar blobs Windows en AArch64 como caso experimental;
la investigacion universal no bloquea el candidato. No se cambia la guarda SPIR-V de
copia de escena ni se da por resuelta la visibilidad de Shepard.

Pendientes de consola: imagenes del paquete nativo, llamadas a gcn_compile, creaciones,
memoria, UUIDs y persistencia/recuperacion real en SD. F2 sigue parcial por tours/escena 3D
y corpus/preconstruccion de pipelines. La publicacion va a una rama de desarrollo de
origin; el codigo historico de `review/me1-ui-9ca95d7` se conserva. FTP requiere revision.


Candidato local: `out/pipeline-cache-check/candidate/manifest.json` y `README.txt`.
NRO `switch/ME1-F22.nro`, 133.419.064 B, SHA-256
`621a8af1fb74232ef9139229500b9cc7e03e318aaf532254784e53933fff0b19`.
`check_nro.py` y escaneo de instrucciones pasan. El paquete y el marcador estricto estan
preparados bajo `candidate/me1/`. La cache del driver se genera en la consola.
Publicacion de codigo/documentos: `origin/dev/e1-f22-pipelines-20261122`.
La rama historica de revision conserva `118a49a2bf96a2bcb663cf3606b6226c352fbda1`.
Evidencia completa y limites: `out/pipeline-cache-check/REPORT.txt`; FTP pendiente de revision.


### F3.2, preflight 22-nov

E1 cotejo el diseno del Investigador con upstream `9ac8b23`. Dependencias concretas,
responsables, siguiente accion y criterios de cierre en [f32-video-core-cut.md](f32-video-core-cut.md).
El constructor headless no crea dispositivo; guest pointers, Core::Memory/backing pages,
PageManager, sparse/BDA y bypass de HLE/heuristicas de copia requieren adaptacion.
El orden de copia de flip_2268 esta cotejado solo en el replay historico. No se ha ejecutado
el backend upstream ni validado un segundo CS, alias o mutaciones. Correccion visual,
conservacion de hashes y consola tienen estados separados en el plan de comprobaciones.


### F3.2, primer resultado ejecutado 22-nov

E1 integra el bootstrap PC y adaptador guest acotado con clases upstream. El CS original
0x4b803f00 se traduce y ejecuta sin HLE; destino completo 8355840 B comparado (256 copiados,
resto sentinel). Pasan siete guardas de memoria y el control negativo sin dispatch falla
como debe. Comandos, procedencia y limites en `docs/f32-video-core-cut.md`; resumen en
`docs/f32-first-executed.json`. Segundo CS, storage image, compute->compute, caches de
recursos y adaptacion de accesos indirectos siguen pendientes. Para draw82 se elige exportar
la frontera GPU del replay antes de seq96/draw83; exportacion aun pendiente. No hay nueva
validacion visual ni hashes de escena, ni prueba de Switch. Responsable E1; cierre del
primer criterio de decision 261 exige dos CS distintos con bytes correctos.


### F3.2: frontera real, segundo CS y cadena (22-nov)

E1 exporta el RT GPU despues de draw82 y antes de seq96/draw83, con solicitud de shader,
registros/descriptores reales, constante, grid y layout. El replay reconstruido completo
conserva su hash presentado. Banco upstream: CS copia original, 8355840 B tiled y lineales
coincidentes con referencia; contorno 12288 B y 24 filas conservados. Segundo CS original:
196608 B correctos. Cadena controlada clear->copy: 196608 B correctos sin espera CPU entre
dispatches. Tres positivos, cinco negativos y spirv-val Vulkan1.3 pasan. SHA-256 estandar
para procedencia; frame_hash mantiene por compatibilidad el algoritmo historico del replay.
El primer criterio de dos CS sobre buffers de decision 261 se acredita LOCALMENTE en PC.
Responsable E1; siguiente accion: imagen storage y dependencias de recursos del backend.
Cierre global pendiente: Core::Memory/PageManager e indirectos, BufferCache/TextureCache,
Liverpool/Rasterizer en vivo, alias de vistas/formatos y Switch. La conservacion de bytes,
contorno y hash no acredita iluminacion ni apariencia completa de escena. Procedencia y
comandos en docs/f32-video-core-cut.md; resumen docs/f32-frontier-results.json. Candidato
F2.2 intacto, sin transferencia nueva.


### Cambio de criterio 267 (22-nov)

La frontera/dos CS quedan como regresiones, no como criterio de cierre arquitectonico.
Responsable E1: definir y verificar contratos de interfaz guest, comandos originales,
especializacion/cobertura de shaders, recursos/alias, barreras y vida util. Responsable
Investigador: validar cada entrega contra correccion, abstraccion, generalizacion y
rendimiento (decision 266). Los resultados anteriores son evidencia de implementacion;
la revision independiente de esta frontera sigue pendiente. F3.2 no integra todavia
Liverpool ni BufferCache/TextureCache completas. FPS y aparicion de Shepard son regresiones.
El paquete F22 ha mostrado cobertura incompleta en consola (decisiones 263-265); no se
considera cobertura general ni se deduce una especializacion concreta de claves truncadas.
El siguiente uso normal permitira traduccion de respaldo; strict queda para pruebas.

### Correccion CPU del informe 18:15 (22-nov)

Responsable E1. Implementacion local comprobada, revision independiente del
Investigador solicitada y pendiente. Contratos, comandos y limites en
`docs/investigator-cpu-20261122-1815.md`; hashes en `docs/cpu-policy-results.json`.
Los helpers CPU incompletos conservan primer incidente RAM sin DIAG y terminan;
unsupported respeta sitio/funcion/mensaje del emisor. PAUSE conserva estado con
YIELD. Hosrun acredita dos incidentes, no retorno y preservacion de estado;
check_nro PASS para NRO/ELF del banco. No es prueba de hardware.

PMULHUW/VPMULHUW reutilizan el lowering signed con multiplicacion unsigned:
32 encodings, 56 casos y 448 ejecuciones por arquitectura, x86 real/ARM64 QEMU,
sin diferencias y con oraculo entero exacto (sin tolerancia NaN). Alias, memoria,
registros altos y VEX.128/256 comprobados. code_012 reemitido con el CFG guardado,
13.114 instrucciones/mismas direcciones y referencias unsupported 2->0. Ensamblado
A78C y lowering FlagM2 liveness-checked limpios. No acredita el corpus completo,
un CFG nuevo ni la ejecucion completa del chunk en el juego. El NRO FTP permanece
intacto. Cierre de este bloque exige revision del Investigador; integracion en otro
candidato y consola siguen pendientes. Retomar despues P1/P2/P3/M1 y WorkScope RAM;
L1, M2, ComputeImageCache general y submits sin draws siguen abiertos explicitamente.

### P1/P2/P3: seleccion exacta y diagnostico reproducible, 22-nov

Responsable E1; revision independiente Investigador pendiente. Implementacion local
parcial, no cierre del bloque. Se deshabilitan comodines con igualdad de bitset,
listas y especializacion compartida entre paquete y caches. PC/AArch64 comprueban
ocho selecciones en ambos ordenes para variantes runtime y dos VS, reconstruccion
de recursos/flatbuf, y rechazo de nulidad distinta. No acredita semantica GPU nula.
Contrato f5 y ME1REQ03: primeros misses con registros/user_data/lecturas en RAM,
presupuesto retenido explicito, exportacion al cierre y productor de la misma ABI.
Dos solicitudes nativas reproducidas, verificacion de paquete sin traduccion y doce
controles negativos. El banco conserva las comparaciones de consultas y no usa
igualdad de firmas SPIR-V como sustituto. Memoria DIAG OFF/contadores de 64 bits
comprobados; arranque/graficos/SD del juego en hardware pendientes.

E2 sobre 8df7d14 genero 995, resolvio 179 y fallo en 0179; quedan 816 sin verificar.
El PASS del productor antiguo no valida esta seleccion. 0463 necesita mas lecturas
que su probe antiguo; se recaptura desde la captura original. 0498 recapturada
falla contra su referencia antigua y sigue rechazada. Un segundo par de E2 solo
difiere en pgm_hash de Info y en OpString SPIR-V: el fingerprint incluye metadatos.
No se ha relajado ni sustituido la comparacion. Dependencia: Investigador debe
contrastar la referencia de 0498 y el contrato de pgm_hash/reubicacion antes de
otro intento de ese par. Evidencia/comandos en docs/shader-contract-review-20261122.md
y docs/shader-contract-results.json. Cierre: resolver esa dependencia, validar el
par requerido y repetir 995 sin deduplicar con el contrato final, seguido de revision.
M1/texturas y tiempos CPU/pared por WorkScope permanecen pendientes; no se avanzan
antes del cierre solicitado. L1, M2 y submits sin draws siguen abiertos. F22 intacto.

### F3.2: revision independiente limitada, 22-nov

La revision acepta los casos como regresiones acotadas, no como cierre de F3.2.
La referencia de escena deriva de una copia Vulkan del replay y usa el mismo tiler
para fuente y esperado; no es un oraculo independiente de CS o de layout. El segundo
CS y la cadena usan backing, constante y dimensiones controladas; no acreditan un
dispatch real de escena. La constante uniforme puede ocultar errores de indice.
La repeticion aislada fija hashes del ejecutable, fixtures, herramientas y resultados;
no acredita retroactivamente el hash del binario historico. Fuente canonica
`out/f32-source-export`; detalle en `docs/f32-evidence-provenance.json`.
Siguiente accion E1: ampliar fixtures no uniformes, contratos de memoria/alias y
dependencias, y validar integracion y consola; cierre sujeto a esas evidencias.

### Integracion MMX y progreso revisado, 22-nov

Responsable E1. Aplicado .8h por prepare_lifter_cpu.py con copia de fuentes y
manifiesto regenerado, sin modificar checkout externo. Siete bloques emitidos
pasan, control antiguo siete fallos; extension AArch64/Linux de 56 casos incluye
16 accesos no alineados y ocho guardas vectoriales. go test/vet y SSE/VEX pasan.
No acredita x87/MMX, enlace del candidato ni ejecucion completa de code_012;
estas dependencias de decision 277 siguen abiertas. Revision del codigo nuevo y
de la extension de pruebas solicitada al Investigador. F22 no cambia.

README/generador y manifiesto historico de 465 fuentes se integran con sus
limites, idempotencia y hashes comprobados. No se toma presencia/porcentaje como
semantica. F3.2 conserva tres positivos/cinco negativos y sus limites documentales.
El bloque de shaders anterior queda cerrado a revision segun respuesta del
orquestador; 0498 es negativo de captura fallida y pgm_hash/OpString son diagnosticos.
No se amplian shaders ni M1/WorkScope en este bloque. Detalles y evidencia en
docs/mmx-integration-20261122.md y docs/mmx-integration-results.json.

### M1 y tiempos por fase: corte local posterior a 2edcc72

Estado: implementado y comprobado localmente por E1; revision independiente y
medicion real Switch pendientes. Reutiliza GuestTextureCache/reserve/retire,
SampledTex y WorkScope existentes. No se introduce cache paralela ni se acredita
sustitucion por TextureCache/PageManager upstream: esa deuda queda abierta y E3
mantiene su experimento separado. Default16MiB se conserva; configuracion explicita
0..4096MiB mediante entorno o /me1/texture-cache-mib.txt en Switch.

El presupuesto solo acota GPU retenida + snapshots host; el trabajo actual puede
necesitar transitorios por encima del limite. Contadores GPU vivos, acumulados de
reservas/liberaciones y pico GPU estan separados. Pico combinado es observado en
puntos del pipeline e incluye capacidades host rastreadas, no todo el heap/driver.
CPU y pared son intervalos exclusivos del hilo worker, no tiempo GPU ni CPU de
otros hilos. RAM/DIAG OFF conserva contadores y vuelca al salir, incluyendo fallos.

Banco PC: 30 jobs alternados por presupuesto, 24 calientes; readbacks y verificacion
posteriores. Pasan 16 hashes generales, 26 PPM completos por cada uno de 0/16/64/256,
recreacion de contexto y memoria cero al limpiar. Paquete propio: cero traducciones
en los bancos. Durante 24 jobs calientes, 0MiB sube 1.577.774.304B; 16/64 suben
1.574.628.576B; 256 sube 12.583.008B con 804 aciertos. A 256 quedan 229.251.136B
retenidos y mediana pared 54,374ms frente a 577,422ms a cero. Esto NO acredita FPS
ni el mismo consumo en consola; hubo carga externa no controlada. Son referencias
correlacionadas del renderer incompleto, no imagen definitiva correcta del juego.

Objetos renderer/runtime I/O compilan para Switch. Banco AArch64 de serializacion
RAM con DIAG OFF pasa, sin I/O antes del dump; sus valores >4GiB son sinteticos,
no una prueba de reservas reales de ese tamano. Fuentes, hashes EOL distinguidos,
comandos, tablas, limites y logs: docs/m1-texture-budget.md y m1-budget-results.json;
datos completos en out/m1-budget-final-v2. El primer parser fallo por intercalado
stdout/stderr; corregido flush solo de la linea PC y repetido en directorio nuevo.

No cierra F1/F4, ownership guest, compute general ni estabilidad de consola.
El fallo real flip896 sigue sin corroborarse con la sonda; no se atribuye al pico
PM4 de flip2268 ni al presupuesto de texturas. El fallo inicial del submit PC
upstream tampoco tiene causa demostrada; identidad es una incompatibilidad
identificada, no diagnostico acreditado (#304). F22 y FTP permanecen intactos.
Siguiente bloque E1: enlace CPU completo con procedencia durante build y contratos.

### Corte FP de fibras integrado (22-nov; pendiente revision independiente)
Reutilizado parche/banco inv-fp-fibers-0deedb7. Ambas declaraciones y ASM
reconstruidos como640B con asserts; objeto actual36/36 y61 instrucciones iguales
al ELF, hash fijado pre/post enlace. Original y parciales son negativos esperados,
no equivalencia acreditada. Documentos fp-fiber-integration.md/fp-fiber-results.json.
No cierra Horizon, cruces guest/HLE completos, politica FP inicial ni MXCSR completo.
ME1-CPU-M1 anterior queda retirado como candidato; F22 archivado preservado.

### Ajuste final de politica de lectura (#308, pendiente revision)
Elimina el bit congelado transitorio antes de elegir el modo; refrescos ya no
lo persisten. Entrada completa de captura original ejercita realmente snapshot
vivo y exacto, mismo SPIR-V/recursos; ausencia exacta sigue siendo error.
995 solicitudes f5 AArch64 actuales pasan sin traduccion de verificacion. PC y
hosrun conservan seleccion8, misses2 y negativos12. 0498 conserva referencias y
cada byte de sus tres rangos procede de su transcript autoritativo, no de022.
Hashes y alcance en shader-frozen-policy-results.json. No acredita GPU/Horizon.

### Candidato CPU/M1/FP local para revision
ME1-CPU-M1-FP reemplaza solo el candidato local CPU prearreglo, preserva F22.
Enlace535/575 y postlink PASS; dos negativos NRO rechazados. Corpus466 objetos
con sustitucion unica code_012; no regeneracion ni equivalencia completas.
Funcion32 casos y shim/callback actuales pasan Linux y hosrun; FP36/36 con
objeto cuyo hash consta pre/post enlace. Ver cpu-m1-fp-candidate.md/manifiesto.
Ocho PNG M1 existentes convertidas sin perdida y enlazadas con su prueba/revision.
Pendientes revision independiente, Horizon, cruces completos/politica FP inicial,
MXCSR, TLS/join/atomicidad y grafica real. No hubo FTP. Flip896 aun no corroborado.
