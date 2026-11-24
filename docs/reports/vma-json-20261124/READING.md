# Lectura del volcado VMA: punto 8

Primera ejecuci?n del punto 8: mismo candidato oficial con GC preventivo activo (valor por defecto) y modo efectivo registrado. Ejecutar hasta pasar la cartela o fallar. Pasar la cartela acredita el recorrido; por s? solo no demuestra la causa del crash previo ni una mejora sostenida. Mantener abiertas las hip?tesis de crecimiento sostenido y pico de fusi?n: pueden coexistir. S?lo programar una segunda ejecuci?n equivalente con GC desactivado si permite resolver una duda concreta, indicando qu? resultado discriminar?a esa duda (#617).

1. Recuperar por FTP los archivos `t8-vma-<run>-c<generaci?n>-oom.json`, los dos `periodic-0.json`/`periodic-1.json`, el `status.log` de esa misma generaci?n, `t8-buffer-fatal.log`, `t8-oom.log`, `t8-telemetry.log`, el `.partial` y `t8-gc-trace.bin`. Conservar originales, SIZE/SHA-256 y manifiesto de descarga. Los peri?dicos se rotan: seleccionar por tick del JSON, no por el n?mero de slot. Un archivo preabierto de cero bytes puede no haber recibido muestra.
2. Verificar JSON completo y correlacionar `ME1Telemetry.build`, `run`, `tick_ns`, `phase` y petici?n con el fatal m?nimo y el journal. Buscar `event=complete errno=0` del mismo tick/fase; `write_or_sync_failed`, destino ausente o JSON parcial no son un volcado confirmado como persistido. Incluso un JSON sint?cticamente completo con fsync fallido no certifica durabilidad. Si falla JSON, conservar la causa m?nima persistida antes de abortar. El tick est? en ns monot?nicos del mismo reloj del sampler; no es hora de pared ni ID de submit.
3. Ejecutar el visualizador original de VMA, con Pillow instalado, y conservar la imagen junto al JSON. El script utilizado en esta prueba tiene SHA-256 `4f781cbdd90f7e01dd89c0097237ee7af13417f91240683b0f3e52a23ead90f3` y est? en `externals/vma/tools/GpuMemDumpVis/GpuMemDumpVis.py` del upstream fijado.

```sh
python3 /home/icasula/e3-t5-f952-20261123/upstream/externals/vma/tools/GpuMemDumpVis/GpuMemDumpVis.py recovered-oom.json -o oom-memory-map.png
```

Este host no tiene Pillow en Python WSL. La prueba usa Python Windows con Pillow 10.4.0; el JSON se copia a un nombre Linux sin `sdmc:` para que sea accesible desde Windows. Desde el worktree, el comando equivalente probado es:

```sh
vis=/home/icasula/e3-t5-f952-20261123/upstream/externals/vma/tools/GpuMemDumpVis/GpuMemDumpVis.py
sample=$PWD/docs/reports/vma-json-20261124/recovered-oom.json
output=$PWD/out/vma-oom-memory-map.png
/mnt/c/Users/halco/miniconda3/python.exe "$(wslpath -w "$vis")" "$(wslpath -w "$sample")" -o "$(wslpath -w "$output")"
```

4. Relacionar los pools/tipos del dibujo con `Heap N`/`MemoryPools` del JSON. Esta versi?n del visualizador agrupa por tipo/pool de memoria y dibuja bloques/dedicados; no produce una imagen independiente por heap. Gris significa hueco dentro de un bloque propiedad de VMA, no RAM libre del sistema. Consultar tambi?n bloques, mayores huecos, tama?os de recursos y asignaciones dedicadas en el JSON.
5. Distinguir las asignaciones Vulkan (`VkDeviceMemory`, bloques/dedicados de VMA) de las subasignaciones/objetos `VmaAllocation`. El snapshot s?lo cubre este allocator, no asignaciones de NVK o del resto del sistema. `driver_budget_valid=false` identifica presupuesto/usage fallback de VMA: no se interpreta como presupuesto real del NVK est?tico de consola, que no expone VK_EXT_memory_budget en 09. La capacidad del heap y el hueco libre VMA no son un m?ximo de nueva asignaci?n del driver.
6. Correlacionar la petici?n de buffer con sus requisitos reales de memoria/alineaci?n en el diagn?stico m?nimo y con la cronolog?a de JoinOverlap, creaci?n/liberaci?n y GC de 5b. El tama?o de petici?n del JSON viene de VkBufferCreateInfo, no sustituye los requisitos del driver. Los locks VMA estabilizan sus estructuras consultadas, pero no convierten la captura global en un instante transaccional de toda la GPU. La imagen por s? sola no prueba fragmentaci?n ni causa del OOM. Ante una regresi?n visual u otra duda concreta, decidir si una segunda ejecuci?n comparable del mismo NRO con GC desactivado resolver?a esa duda; no se exige A/B de rutina antes de leer la primera ejecuci?n activa (#617).

La muestra publicada es un fallo inyectado de VMA real sobre Vulkan simulado, con identidades fixture, no una captura de consola. [JSON](recovered-oom.json), [imagen](oom-memory-map.png), [journal](oom-status.log), [m?nimo](oom-minimum.log) y [costes/alcance](README.md) permiten comprobar el procedimiento sin atribuir el fallo real de 09.

## Correlaci?n con una petici?n de fusi?n fallida

[Contrato publicado para E3](FUSION_CORRELATION.md). El JSON schema=1 ya contiene build/run/tick_ns, fase, tama?o pedido y VkResult; el m?nimo fatal conserva la causa exacta y se sincroniza antes del JSON. Esos campos solos no identifican inequ?vocamente un JoinOverlap cuando hay peticiones del mismo tama?o. No atribuir una petici?n fallida al evento CREATE m?s cercano sin cerrar el identificador de petici?n y su v?nculo con los IDs absorbidos. Una creaci?n que falla puede no tener ID publicable ni emitir BUFFER_CREATE; se debe registrar el intento antes de la asignaci?n, separado de una creaci?n completada.
