# Hipótesis de memoria y bajo rendimiento sobre NRO 133 (01-12-2026)

Orquestador: el usuario pidió revisar memoria y rendimiento directamente sobre el código y las telemetrías actuales. Este informe recoge los hallazgos verificados en los logs físicos de NRO 133 (`out/physical-results-20261201/game133/`), la sonda de memoria `132b` (`out/physical-results-20261201/probe132b-analysis.txt`), las fuentes efectivas de renderer/driver/runtime de 133 y el desensamblado de `out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf`. No se ha modificado ni commiteado ningún árbol del equipo.

## Foto real de los ~200 ms/frame en consola (NRO 133)

En las dos ejecuciones físicas recogidas de `game133` (`1e8ea1ab…` y `7a7e4fd6…`), en la Normandía el tiempo de frame se estabiliza en **184–200 ms/frame (~5 FPS)** con este reparto:

- **Hilo principal guest (Core 0):** `cpu_main_ms = 4.960–5.014 ms` en ventanas de ~5,25 s (**95–100 % de ocupación continua**), con `gpu_wait_ms = 0`, `spin_wait_ms = 2–5` y `sleep_wait_ms = 48–61`. Otros hilos guest (`t21`, `t19`, `t18`) consumen en paralelo otros 3–4 s de CPU por ventana. Es el cuello dominante.
- **Command Processor (`R`, Core 4):** **31–66 ms/frame** (`pm4 = 25–57 ms`, `scan = 7,2–17,9 ms`, `t351_flush = 3,6–4,8 ms`). Aunque se acelerase la CPU del juego, este hilo por sí solo pone un techo de ~15–30 FPS.
- **GPU (`gpu_ns`):** **20,6–35,3 ms/frame** a 1920×1080 nativo (`effective_pixels = 2.073.600`), con 8–10 submits por frame. Es un techo secundario (~28–48 FPS), no la causa actual de los 200 ms.

## Hipótesis de memoria y caché CPU↔GPU

### 1. `T351` flushea ~50 MB/frame sin filtrar y OunceVK usa `dc civac` en vez de `dc cvac` (prioridad alta)

- **Evidencia en renderer (`/home/icasula/e2-t1404-merged/source/buffer_cache.cpp:834-837`):** en `BufferCache::SynchronizeBuffer`, cuando el buffer cae en la arena importada `T351`, se ejecuta `T351::QueueFlush(device_addr - imported_bias, size)` **incondicionalmente** en cada uso e ignorando los rangos sucios de `ForEachUploadRange` (pasa `[](u64, u64){}`).
- **Evidencia en consola (`game133` `t8-buffer.log`):** `imported_hit = 4.626.289` y `t351_flush_bytes = 288 GB` en 19.442 flushes (~15 MB por flush, **~50 MB/frame** de buffers que incluyen vértices e índices estáticos sin modificar), consumiendo 3,6–4,8 ms/frame en el CP.
- **Evidencia en driver (`/home/icasula/e2-ouncevk-va-reserve-06d7dbd/src` commit `a904c24b`, `nvkmd_nvgpu_native_host_mem.c:197-221`, `nvkmd_nvgpu_native_mem.c:64-78`, `nvkmd_nvgpu_native_cache.h:15-29`):** tanto `sync_to_gpu` (`vkFlushMappedMemoryRanges`) como `sync_from_gpu` (`vkInvalidateMappedMemoryRanges`) llaman a la misma rutina `nvkmd_nvgpu_native_dcache_clean_invalidate`, que ejecuta **`dc civac` + `dsb sy`**.
- **Mecanismo de degradación:** para un flush hacia GPU (`sync_to_gpu`) ARM64 solo necesita **`dc cvac`** (limpiar hacia PoC conservando las líneas en caché CPU). Usar `dc civac` (limpiar **e invalidar**) sobre ~50 MB/frame (~800.000 líneas de 64 B por frame) difunde invalidaciones por todo el dominio inner-shareable y expulsa de L1/L2/L3 de los 6 núcleos la propia memoria guest sobre la que están trabajando Core 0 y los workers.

### 2. Alcance esperado de NRO 135 (`cached-upload-on133`) y VMA `type2_used = 0`

- `probe132b` acreditó que `type=1` (`HOST_COHERENT`, sin caché) lee **8,44× más lento** (1,04 GB/s) que `type=2` (`HOST_CACHED`, 8,78 GB/s). En `game133`, VMA reporta `type1_used = 252 MB` y `type2_used = 0`.
- **Matiz crítico de los datos de 133:** en `game133`, gracias a `T351`, `staging_hit = 0` y `upload_ns = 0` durante los 5.856 frames. La ruta `BufferCache::UploadCopies` / `OnUploadStaged` que migra NRO 135 apenas se dispara en la Normandía para buffers. Conviene validar NRO 135 como prueba limpia de la ruta cached, pero **no esperar que resuelva por sí sola los 200 ms/frame**.

### 3. `DirtyScanner` (`T8_HASH_TRACKED`) borra su caché por frame en cada `NotifyWrite` y rehashea 10–22 MB/frame (prioridad alta en CP)

- **Evidencia en código (`t8_diag_switches.h:42`, `t8_dirty_scanner.h:99-103,164-171,210-235`):** `T8_DIAG_HASH` arranca en `T8_HASH_TRACKED`. Cada escritura interceptada (`lift_fast_memcpy`, `lift_fast_memset`, `sceFios`, `free` en memoria directa `[0x40000000..0xe0000000)`) llama a `NotifyWrite` (**3,73 millones de veces** en `game133`) y hace `g_ext_epoch.fetch_add(1)`.
- En `ScanImage()`, cada vez que cambia `g_ext_epoch` se ejecuta `++g_gen; t400_scanned_images.clear();`. Eso **borra el registro de imágenes ya escaneadas en el mismo frame** por cualquier `memcpy` en otra región de memoria directa, obligando a repetir paseos página a página (**146,6 millones de `gen_skips`** en `game133`).
- Además, `SafetyFrames = 32` fuerza rehash de páginas limpias cada 32 frames: en la Normandía (`run 1 seq=55..56`) se hashean **19,4–22,3 MB/frame** (`scan = 17,2–17,9 ms/frame`).
- **Subidas repetidas de imagen:** en la Normandía `img_upload_bytes` alcanza **41,4–42,0 MB/frame** (`t400_top` señala `0x7e440000` con 8.161 subidas y `0x7a3d0000` con 3.940 subidas), arrastrando trabajo de detile en CP y copias en GPU cada frame.

### 4. Presión contra el presupuesto VMA de 2 GiB (prioridad media)

- En `game133` (`t8-buffer.log`), `vma_block_bytes = 2.144 MB` queda clavado en el límite `effective_budget_bytes = 2.147 MB` (2 GiB), con `driver_peak = 2.659 MB`, `returned_to_driver = 738 MB` y **`tex_evicted = 1.446`** texturas expulsadas, pese a que el proceso dispone de ~9,5 GB (`process_total = 9.596 MB`). Si se expulsan texturas activas de la escena, reaparecen subidas y detile innecesarios.

## Hipótesis de CPU traducida y runtime (causa principal de los 200 ms)

### 5. Emulación TSO con `DMB` en el 6,04 % del código traducido y `.text` de 181 MB (prioridad máxima)

- **Evidencia en el binario real (`133-savedata-names-ME1-nx2.elf`):**
  - La sección `.text` ocupa **181 MB** (`0x00000000` a `0x0aced3c0`), lo que impone una presión muy alta sobre I-cache e iTLB.
  - En una muestra de 2 MB de código traducido (`0x01000000..0x01200000`, 524.288 instrucciones) hay **31.658 instrucciones `dmb` (6,04 %, 1 de cada 16,5 instrucciones)**: aproximadamente 75 % `dmb ishld` tras cargas y 25 % `dmb ish` antes de escrituras.
  - Aparecen **`dmb ish` y `dmb ishld` incondicionales incluso en accesos a pila local** (ej. `0x100004c: dmb ish; str x24, [x28, x16]` sobre `x25 - 0xa18`), y en los accesos condicionados (`tbz w7, #4, L_tso_ok_…`) cada acceso de memoria se expande a 5–6 instrucciones.
- **Mecanismo de degradación:** un `dmb` cada ~16 instrucciones anula la ejecución fuera de orden, el *store buffer* y el paralelismo a nivel de memoria del núcleo ARM64, además de multiplicar el tamaño del código.

### 6. `_recomp_indirect_call` con 4 barreras por llamada virtual y cuota de 4.096 (prioridad alta)

- **Evidencia en el binario real (`_recomp_indirect_call` en `133-savedata-names-ME1-nx2.elf`):**
  - Incluso en **acierto** de `recomp_indirect_cache` (tabla global direct-mapped de 4.096 entradas), ejecuta **3× `ldar` + 1× `dmb ishld`** (`stop_pending`, `recomp_sample_enabled`, secuencia de caché y barrera de lectura).
  - En cada llamada indirecta decrementa `lift_quota_left` (cuota 4.096): al agotarse salta al camino lento con **volcado y restauración de 608 bytes** (`q0..q31` + GPRs + `nzcv`), llama a `me1_diag_block()` y entra en `recomp_lookup_guest()` (`ldadd` atómico global en `0xa496a70` + búsqueda binaria sobre 75.320 entradas).
- En un motor C++ de llamadas virtuales intensivas como UE3, esta sobrecarga golpea directamente a Core 0 y a los workers.

### 7. Contención en locks globales de heap, semáforos y HLE (prioridad media-alta)

- **Heap (`runtime/switch/source/lift_heap.c` en `06a3fc77`):** todas las llamadas guest a `malloc`/`free`/`realloc` de todos los hilos pasan por un único mutex global `g_heap_lock`. Además, cada `free()` en el rango de memoria directa llama a `lift_vc_invalidate_checked`.
- **Semáforos (`runtime/switch/source/lift_threads.c` en `06a3fc77`):** todos los semáforos PS4 comparten un único `sema_lock` y una única variable de condición global `sema_changed` despertada con `lift_cond_broadcast` (`sema_wake_all`), generando despertares masivos innecesarios (*thundering herd*).
- **Despacho HLE (`runtime/bare/libc_shims.c` / `sw_libc_shims125.c`):** resolución por comparaciones de cadenas (`str_eq`/`str_pref`) y serialización en `misc_service_lock`, ya detallada en `docs/reviews/20261129-fnvounce-mejoras-cpu.md`.

## Overhead de instrumentación siempre activo en NRO 133

### 8. `Blackbox116` y `VA1354` activos sin guarda en la ruta caliente del renderer (prioridad media-alta en CP)

- **Evidencia en el ELF de 133 y en `/home/icasula/e2-t1404-merged/source/commands116.h`, `blackbox116.h`, `va1354.h`:** hay **127 puntos de llamada** a `Blackbox116::` (`pipelineBarrier2`, `copyBuffer`, `copyBufferToImage`, `StreamBuffer::Map`, `beginRendering`, `Dispatch`) **sin ningún `if (enabled)`**.
- Cada comando invoca `ClockNs()`, adquiere el spinlock global `registry_lock`, sondea una tabla de 16.384 entradas (1,5 MB, hasta 64 pasos) y copia al ring (`CommandRow` ~350 B; `Blackbox116::Dispatch` ~**35 KB** por su `std::array<Binding, 256>`).
- `VA1354` bloquea su mutex, recorre linealmente 8.192 entradas y realiza `::write()` directo a SD (`candidate1354-va.log`) en creación y mapeo de buffers. Además, `vkpc_saves` mete pausas puntuales de ~270 ms (`vkpc_save_ms = 1.898 ms` en 7 guardados).

## Techo secundario de GPU

- En `game133`, `gpu_ms` en la Normandía se sitúa entre **20,6 y 35,3 ms/frame** a 1920×1080 nativo. Este bloque no explica los 200 ms actuales, pero fijará el techo una vez bajen CPU y CP; parte de ese coste viene además de los ~42 MB/frame de copias/detile de imágenes y los 8–10 submits/frame.

## Tareas propuestas (una candidata aislada por cambio, sobre base 133)

1. **Cerrar captura válida del perfil NRO 136 (habilitador).**
   - Objetivo: obtener `guest-functions.bin` completo y `PF_DRIVER` válido en la Normandía para cuantificar qué porcentaje exacto de los ~5.000 ms de Core 0 corresponde a código traducido (`DMB`/I-cache), `_recomp_indirect_call`, `g_heap_lock`, `sema_lock` y HLE.
   - Hecho: top funciones guest + runtime atribuido con pérdidas cero y correlación con `t8-telemetry.log`.
2. **Cambiar `sync_to_gpu` en OunceVK de `dc civac` a `dc cvac` (barato, aislado, alto impacto potencial en caché CPU).**
   - Separar `nvkmd_nvgpu_native_dcache_clean` (`dc cvac` + `dsb sy`) para `sync_to_gpu` y mantener `dc civac` + `dsb sy` únicamente para `sync_from_gpu`.
   - Hecho: pruebas de visibilidad CPU→GPU limpias y medición física sobre 133 comparando `frame_ms`, `cp_t351_flush_ns` y `cpu_main_ms`.
3. **Filtrar `T351::QueueFlush` por rangos realmente sucios en `buffer_cache.cpp:834` (barato, aislado).**
   - Encolar `T351::QueueFlush` dentro del callback de `ForEachUploadRange` (o solo para rangos CPU-modificados) en vez de flushear el rango completo en cada `SynchronizeBuffer`.
   - Hecho: sin regresiones visuales en la Normandía y caída medida de `t351_flush_bytes` y `cp_t351_flush_ns` respecto a los 288 GB / 3,6–4,8 ms de 133.
4. **Corregir el borrado de `t400_scanned_images` en `T8_HASH_TRACKED` e identificar `0x7e440000` y `0x7a3d0000` (Investigador + candidata CP).**
   - En `t8_dirty_scanner.h`, evitar que un `NotifyWrite` global en modo `T8_HASH_TRACKED` limpie `t400_scanned_images` (el bitmap por página ya marca qué páginas concretas se ensuciaron) y auditar qué recursos corresponden a `0x7e440000` y `0x7a3d0000` que generan ~42 MB/frame de `img_upload_bytes`.
   - Hecho: reducción medida de `gen_skips`, `scan_ns` y `img_upload_bytes` sin artefactos de texturas.
5. **Reducir `DMB` en el lifter, empezando por accesos a pila local y accesos normales (mayor potencial sobre los 200 ms, coordinado con T837/B1 y punto 4 de `20261129-fnvounce-mejoras-cpu.md`).**
   - Eliminar `dmb ish`/`dmb ishld` en accesos a pila local y medir en la Thor la variante con barreras solo en atómicos/`lock`, validando con pruebas de estrés multihilo antes de llevar a consola.
   - Hecho: puerta funcional + estrés multihilo en PASS, reducción medida de tamaño de `.text` y mejora en tiempo de frame CPU.
6. **Aligerar `_recomp_indirect_call` (en línea con punto 1 de `20261129-fnvounce-mejoras-cpu.md`).**
   - Eliminar las barreras redundantes (`3× ldar + dmb ishld`) en el camino rápido de acierto, quitar la cuota cooperativa de 4.096 cuando corre en modo de hilos nativos y eliminar el `ldadd` global de `recomp_lookup_guest`.
   - Hecho: regresiones de despacho en PASS y ganancia medida en la Thor y en consola.
7. **Desactivar o condicionar `Blackbox116` y escritura síncrona de `VA1354` en builds de rendimiento.**
   - Poner guarda de compilación o flag congelado al arranque para evitar los 127 hooks (`ClockNs`, `registry_lock`, copias de `Dispatch` de 35 KB) cuando no se diagnostica un crash de GPU.
   - Hecho: diferencia medida en `cp_pm4_ns` / `R_ns` frente a 133.
8. **Condvar por semáforo en `lift_threads.c` y revisar contención de `g_heap_lock` (tras ver peso en perfil 136).**
   - Sustituir el `sema_changed` global con `broadcast` por despertar dirigido por semáforo/waiter, y evaluar caché por hilo o particionado en `lift_heap.c` si `g_heap_lock` aparece caliente en el perfil 136.
   - Hecho: pruebas de concurrencia de semáforos/heap en PASS y reducción de espera/CPU en consola.

## Orden recomendado

1. Cerrar captura de perfil válida con NRO 136 (tarea 1) para fijar el reparto exacto de Core 0.
2. En paralelo, preparar las candidatas baratas de memoria/caché y CP: `dc cvac` en OunceVK (tarea 2), `T351::QueueFlush` filtrado (tarea 3), limpieza de `DirtyScanner` + diagnóstico de los 42 MB/frame de imágenes (tarea 4) y desactivar `Blackbox116` (tarea 7).
3. En la línea de CPU traducida (el bloque que domina los 200 ms): reducción de `DMB` (tarea 5), aligerado de `_recomp_indirect_call` (tarea 6) y, según confirme el perfil 136, semáforos/heap/HLE (tarea 8 y `20261129-fnvounce-mejoras-cpu.md`).
