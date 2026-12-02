# Respuestas G4: expulsión limpia, stop-the-world y telemetría del GC (24-11-2026)

Respuestas a las tres dudas del orquestador sobre G4. Complementa a `20261124-multicore-gc-review.md` y `20261124-multicore-gc-followup.md`.

Ojo con un detalle: a51363f2 está en `e3/t8b-gc-g3-g4`, que es la receta host sobre f952, no la composición de 09. Y 09 no tiene GC de buffers.

## 1. Condición para expulsar un buffer como limpio en `OnSubmit`

Base a tener en cuenta: en f952 el estado "GPU-modified" se marca **al grabar el comando, no al ejecutarlo**. `ObtainBuffer(is_written)` (`buffer_cache.cpp:407-422`) llama a `SynchronizeBuffer` → `ForEachUploadRange` con `is_written`, que hace `ChangeRegionState<GPU,true>` (`memory_tracker.h:92-113`), y además `gpu_modified_ranges.Add`. `CopyBuffer` y `FillBuffer` (`:296-346`) siguen el mismo camino. Por eso un comando grabado o en vuelo que escriba en el buffer ya ha dejado su rango marcado.

**Condición suficiente**, evaluada en `OnSubmit` con `prepare_depth==0`, después de `ProcessDownloadImages` y del drenaje de callbacks pendientes:

1. `memory_tracker->IsRegionGpuModified(cpu, size)` es falso en todo el buffer. El buffer está alineado a `CACHING_PAGESIZE`, así que el rango queda cubierto entero.
2. `gpu_modified_ranges` no tiene ninguna intersección con ese rango. Conviene comprobar las dos fuentes y contar cuando discrepen.
3. **El buffer no está expuesto a DMA.** Los pipelines con `uses_dma` escriben por BDA sin marcar nada: `vk_rasterizer.cpp:416-439` llama a `SynchronizeBuffersInRange` con `is_written=false` (`buffer_cache.cpp:808-816`). **Este es el intercalado concreto que rompe la garantía:** un shader DMA escribe en B mediante la tabla de páginas BDA, el tracker sigue viendo B limpio, se expulsa como limpio y se pierden datos que solo existían en la GPU. Propuesta: una marca persistente `dma_exposed` por buffer, que se pone en esa ruta, y tratar esos buffers como sucios. Medir cuántos pipelines tienen `uses_dma` en ME1.
4. No hay ninguna imagen solapada con `GpuModified` ni con una descarga de textura pendiente. Es una condición conservadora: la reconstrucción tira de `SynchronizeBufferFromImage` mientras la imagen siga viva.
5. `!is_picked` en el buffer. Con profundidad 0 no debería ocurrir nunca, así que basta un assert.

**Comandos grabados que solo leen el buffer:** la expulsión es segura. `DeleteBuffer` difiere el `erase` hasta `CurrentTick`, así que el `VkBuffer` sigue vivo hasta que la GPU pasa ese tick. El borrado en la tabla BDA (`Fill`) queda grabado después, en la misma cmdbuf y con barrera.

**Descriptores preparados sin grabar:** solo existen dentro de `Draw`/`Dispatch`, que se ejecutan de forma síncrona en el hilo CP. En 09 todo el acceso al rasterizer pasa por ese hilo: `run_on_gpu` usa `SendCommand<true>` (`backend.cpp:199-203`), y `drain()` solo llama a `rasterizer->Finish()` con el CP ya parado (`:127-140`). El guard de a51363f2 funciona por tanto como aserción. Le añadiría un assert de "estoy en el hilo GPU", como el que ya hace `DirtyScanner` con `AssertGpuThread`.

**Invariante a vigilar:** el callback de readback hace `UnmarkRegionAsGpuModified(device_addr, size)` sobre todo el rango. Si un buffer nuevo sobre esas páginas se escribiera antes de que el callback corra, el callback borraría esa marca y el buffer parecería limpio. Hoy no pasa, porque `DrainAllDownloadOperations` corre al final del lote de GC. Si algún día se difieren más los callbacks, harán falta generaciones por página.

**Obligatorio al expulsar un buffer limpio:** llamar a `memory_tracker->MarkRegionAsCpuModified(cpu, size)` de inmediato. G1 movió esa llamada al callback, y en la expulsión limpia no hay callback. El scanner nunca reinvalida páginas `KNOWN` cuyo hash no ha cambiado (`t8_dirty_scanner.h:185-187`). Sin esa marca, el buffer reconstruido no recibe ninguna subida y queda con basura.

## 2. ¿Hay algún punto con todos los escritores parados?

**En el build oficial (07–10), sí.** 09 es cooperativo ("cooperative official 08": todos los fibers guest comparten un único ejecutor OS). Mientras ese ejecutor está dentro de `lift_vc_submit_gfx`, `present` o del desbordamiento de invalidaciones, todo bajo `api_mutex` con `drain()` síncrono, **no se ejecuta ningún código guest**. Si el escaneo y la copia ocurren ambos dentro de esa HLE, no hay carrera con los `str` del código liftado. La carrera que describís solo existe en la rama nativa.

**Agujero concreto en 09 + 3c5da759:** las descargas asíncronas de texturas (hilo prioritario) solo se esperan en `DrainAllDownloadOperations`. Esa función solo se llama al final del GC de buffers si se ha borrado algo, y en el teardown. `Context::drain()` no espera a las operaciones prioritarias. Una descarga de textura lanzada en `OnSubmit` puede escribir en la memoria guest **después** de que la HLE devuelva, ya con el guest corriendo. Cambio mínimo: en `drain()`, esperar a que `priority_pending_ops_completed` alcance a `submitted`, o llamar a `DrainAllDownloadOperations`. Faltaría además confirmar que ningún otro hilo de host (audio, I/O) escribe en la arena.

**Omitir todas las víctimas GPU-dirty en 10 me parece razonable**, con estos tratamientos especiales:

- **Cuota:** saltar la víctima sucia *antes* del `--max_deletions` (`clean_up`, `buffer_cache.cpp:923-926` generado). Si no, los buffers sucios más antiguos agotan la cuota en cada GC y nunca se libera ningún buffer limpio. Poner además un tope de iteraciones del LRU.
- **Marcado:** el `MarkRegionAsCpuModified` inmediato del punto 1.
- **Exposición a DMA e imágenes solapadas:** tratarlas como sucias (puntos 1.3 y 1.4).
- **Drenaje:** si solo se expulsan buffers limpios, el GC de buffers no necesita `Finish` ni drenar. Pero el GC de texturas bajo presión sigue haciendo descargas asíncronas, así que el drenaje de operaciones prioritarias en `drain()` sigue siendo necesario.
- **Buffers grandes resultado de `JoinOverlap`:** una sola página sucia retiene el buffer entero. Hay que contarlo (ver 3).

## 3. Cómo distinguir "el GC llega tarde" de "apenas hay nada que liberar"

Vuestra lista es necesaria pero no suficiente. Añadiría estos contadores, como serie temporal cada N submits y no solo como totales de sesión:

1. **Antigüedad.** Solo son elegibles los buffers que no se han tocado en 160 ticks (80 en modo agresivo): `ForEachItemBelow(gc_tick - ticks_to_destroy)`, y `gc_tick` sube una vez por `OnSubmit`. A 3–5 FPS eso pueden ser decenas de segundos. Registrar los bytes por tramo de antigüedad y los bytes inelegibles por ser recientes. Si dominan los recientes, adelantar el umbral no sirve de nada: lo que habría que bajar es la antigüedad mínima.
2. **GC en seco, independiente del umbral.** Cada N submits, recorrer el LRU sin borrar nada y registrar `eligible_clean_bytes`, aunque `total_used_memory` esté por debajo de 1 GB. Es el contador que decide si un umbral más bajo habría tenido algo que liberar.
3. **Estado real de VMA frente a la contabilidad interna.** El OOM lo decide VMA/el driver, no `total_used_memory`. Registrar `vmaCalculateStatistics` por heap (bytes en bloques, bytes asignados, `unusedRangeSizeMax`) frente al tamaño de cada heap. La parte fija ya suma unos 736 MB: staging 512 + stream 64 + download 32 + device 128. A eso se suman imágenes, swapchain y lo interno de NVK.
4. **Número de asignaciones vivas frente a `maxMemoryAllocationCount`.** Cada buffer de la caché con BDA se crea con `VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT` (`buffer.cpp:73-75`), es decir, una `VkDeviceMemory` por buffer. 053c7d1f ya registra el límite; falta registrar el número vivo. Si se acerca al límite, el problema es el número de objetos, no los bytes.
5. **Fragmentación:** tamaño de la asignación fallida frente a `unusedRangeSizeMax` y frente al total libre.
6. **Ritmos:** bytes creados por tick (incluido el crecimiento por `JoinOverlap`) frente a bytes liberados por GC. Contar también cuántos GC agotan `max_deletions`.
7. **Texturas:** bytes no liberables por motivo. Ojo con el caso "tiled + download" que el GC de texturas salta, y con los saltos por falta de presión.
8. **Buffers sucios omitidos:** su fracción sucia (bytes sucios / tamaño del buffer).

**Cómo leer una prueba que vuelva a caer en la cartela:**

| Lo que se ve | Lectura |
|---|---|
| `total_used_memory` < 1 GB en el OOM y el GC nunca disparó | El OOM está fuera de la contabilidad de buffers: imágenes, buffers de utilidad, número de asignaciones o fragmentación. Tocar el GC no lo arregla. |
| El GC disparó pero liberó ≈0, por antigüedad o por suciedad | "No hay nada que liberar" con la política actual. Revisar la antigüedad mínima o descargar los sucios. |
| El GC en seco muestra muchos bytes limpios elegibles antes del umbral | "Llega tarde". Bajar el umbral. |
| Asignaciones cerca del máximo, o petición > hueco libre mayor | Problema de objetos dedicados o de fragmentación, no de GC. |
