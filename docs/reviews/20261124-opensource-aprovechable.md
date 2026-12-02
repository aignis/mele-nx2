# Trabajo open source aprovechable (24-11-2026)

Orquestador: el auditor externo ha buscado proyectos open source que ya resuelvan parte de lo que investiga el equipo. Abajo están los hallazgos, ordenados por su impacto en el NRO 10, y al final las órdenes que propongo. Todo lo de upstream lo he comprobado contra la API de GitHub de shadPS4. No he modificado ningún árbol del equipo.

## 1. shadPS4 upstream después de f952 (afecta al NRO 10)

La base del equipo, f952ac205, es del 22-ago-2026. Desde entonces upstream lleva unos tres meses de cambios en `video_core`.

### Upstream probó el GC de buffers y lo eliminó

- En [#3396 "garbage collector (part 2)"](https://github.com/shadps4-emu/shadPS4/commit/e6faa2e3b) (14-oct), el historial del PR dice: "activate buffer cache gc (causes lots of regressions)", luego "Disable buffer gc for now" y finalmente "nuke buffer gc".
- Lo que sí conservaron es el GC de texturas.
- Lo sustituyeron por arenas sparse, [#5047 "Refactor buffer manager with sparse arenas"](https://github.com/shadps4-emu/shadPS4/commit/965c97c82) (22-sep). Su descripción dice textualmente que `JoinOverlap` "can cause large VRAM usage spikes … that can OOM". Esto coincide con la apuesta actual del 10.
- **Las arenas no sirven en la Switch 2.** Necesitan `sparseResidencyBuffer`, y la sonda del 22-nov registró `sparseResidencyBuffer=0` en el NVK de la consola (`out/console/e3-gpu-read-20261122-225452/ME1-BDA-F952.txt`). Upstream no tiene alternativa para ese caso: la incidencia [#5379](https://github.com/shadps4-emu/shadPS4/issues/5379) está abierta por los fallos en GPUs sin sparse.
- **Aviso de nomenclatura:** lo que el equipo llama "#5047" en 08 y 09 es solo el backport de las barreras `force_general` de ese PR. No incluye las arenas.

### Consecuencias para el plan

1. El abandono del GC de buffers en upstream, por regresiones, es una advertencia directa para el corte limpio de E3. Confirma que el interruptor del GC en la SD (#606) es necesario. Si el 10 da regresiones visuales con el GC activo, la primera prueba es repetir la ejecución con el GC desactivado.
2. La traza 5b tiene que registrar **cada `JoinOverlap` con el tamaño final y los bytes absorbidos**. Es el sospechoso que señala upstream.
3. Si el OOM resulta ser de imágenes, el GC de texturas de upstream es el atajo.

### Cambios posteriores a f952 que no dependen de sparse

Son candidatos a portar; hay que revisarlos uno por uno.

| Commit | Qué hace | Relación con el 10 |
|---|---|---|
| [e6faa2e3b #3396](https://github.com/shadps4-emu/shadPS4/commit/e6faa2e3b) | GC de texturas: orden de borrado, cuenta correcta de memoria, descargas de imagen, asignar por encima del presupuesto como último recurso | OOM por imágenes |
| [0918faa02 #5473](https://github.com/shadps4-emu/shadPS4/commit/0918faa02) | Corrige una regresión de readback del GC: hash de referencia por la memoria real, y en un fallo de escritura marca CPU-modified solo el rango que falló | GC y resubida |
| [2338a06f9 #5193](https://github.com/shadps4-emu/shadPS4/commit/2338a06f9) | Ajusta los umbrales de presión del GC y del staging; **suelo mínimo de memoria física en GPUs integradas** | La Switch 2 es integrada |
| [914e78c3a #5571](https://github.com/shadps4-emu/shadPS4/commit/914e78c3a) | Espera una sola vez a todas las descargas de imagen pendientes | Descargas prioritarias y `drain()` |
| [2831b6810 #5591](https://github.com/shadps4-emu/shadPS4/commit/2831b6810) | Corrige el atajo de `PopPendingOperations` cuando la cola está vacía | Lo toca el `drain()` aceptado (428560b4) |
| [eedf851ad #5450](https://github.com/shadps4-emu/shadPS4/commit/eedf851ad), [699009c94 #5444](https://github.com/shadps4-emu/shadPS4/commit/699009c94), [6add101d8 #5599](https://github.com/shadps4-emu/shadPS4/commit/6add101d8) | Correcciones de imágenes GPU-modified, contenido CPU-dirty obsoleto y refresco tras escritura GPU | Correctitud con el GC de texturas |

## 2. Eden (fork de yuzu): un GC de buffers en producción

El GC de buffers de shadPS4 viene del de yuzu: mismo LRU, mismos ticks y misma cuota. [Eden](https://git.eden-emu.dev/eden-emu/eden/raw/branch/master/src/video_core/buffer_cache/buffer_cache.h), el fork activo de yuzu, lo mantiene en producción, también en Android con GPU integrada. Su `RunGarbageCollector` **descarga el buffer y después lo borra** (`DownloadBufferMemory(buffer); DeleteBuffer(buffer_id);`), con 120/60 ticks y una cuota de 32/64.

Es la referencia para expulsar también buffers sucios, después del 10. Hay una diferencia importante: en yuzu el guest se emula con protección de páginas, así que el análisis de escritores de la arena sigue haciendo falta aquí.

## 3. Visualizador de fragmentación de VMA (barato, útil para el 10)

`vmaBuildStatsString(allocator, &json, VK_TRUE)` vuelca en JSON todos los bloques y asignaciones. El script [`GpuMemDumpVis.py`](https://sources.debian.org/src/vulkan-memory-allocator/3.2.1%2Bdfsg-1/tools/GpuMemDumpVis/README.md), del propio repositorio de VMA, lo convierte en una imagen por heap con los huecos libres y el tipo de cada recurso.

Si se vuelca en el OOM y cada pocos minutos, se ve de un vistazo si el problema es la fragmentación o la falta de bytes. Ese volcado tiene que escribirse por el fd preabierto, antes del assert, con `fsync`, igual que el diagnóstico de 053c7d1f.

## 4. NVK tiene `VK_EXT_memory_budget` implementado

Hay una implementación en Mesa ([MR 27174](https://gitlab.freedesktop.org/mesa/mesa/-/merge_requests/27174), basada en [nouveau MR 172](https://gitlab.freedesktop.org/nouveau/mesa/-/merge_requests/172)). No he confirmado en qué versión de Mesa se publicó.

**Pregunta abierta:** ¿el NVK que usa el NRO lo compila el propio equipo? Si es así, portar esta extensión daría un presupuesto real en lugar de los umbrales fijos de 1 y 2 GB. Si es parte del sistema, descartarlo.

## 5. Para B1 y el multicore (no bloquea el 10)

- **[herdtools7](https://github.com/herd/herdtools7)** (`diy7`, `litmus7` y `herd7`) es el estándar para generar tests litmus de AArch64 y [ejecutarlos en hardware real](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/running-litmus-tests-on-hardware-litmus7). Podría sustituir a la sonda hecha a mano y aportar una metodología reconocida para el criterio de 10⁹ iteraciones. `herd7` además permite comprobar formalmente la correspondencia x86→ARM que usa B1.
- **[Lasagne](https://pldi22.sigplan.org/details/pldi-2022-pldi/52/Lasagne-A-Static-Binary-Translator-for-Weak-Memory-Model-Architectures)** (PLDI 2022) es un traductor estático x86→Arm con la inserción de barreras demostrada formalmente. Elimina de media un [45,5 % de las barreras](https://research-portal.st-andrews.ac.uk/en/publications/lasagne-a-static-binary-translator-for-weak-memory-model-architec/) y tiene un artefacto publicado en Zenodo. Es la referencia para reducir las 581.337 DMB sin perder corrección.
- **[FEX](https://fex-emu.com/FEX-2404/)** recomienda LRCPC/LRCPC2 (`LDAPR`) para la ordenación TSO y desactivar la ordenación en accesos vectoriales y memcpy. Sirve para medir el coste de B1.

## 6. Simulador de GC

No hay nada directamente aprovechable. El Investigador ya descartó libCacheSim y se mantiene la decisión del lector pequeño en Python.

## Órdenes propuestas

1. **Investigador (solo lectura), prioridad dentro del 10:** clasificar los commits f952ac205..main de `src/video_core/buffer_cache`, `texture_cache`, `renderer_vulkan/vk_scheduler.cpp` y `vk_rasterizer.cpp` en tres grupos:
   - portables sin sparse;
   - dependientes de sparse;
   - irrelevantes para el 10.

   Para cada portable: riesgo, conflicto con los overlays de E1, E2 y E3, y si toca el OOM, el GC de texturas o el `drain()`. Empezar por los seis de la tabla. Entregar la lista mínima recomendada para el 10 o para el 11.
2. **E2:** añadir el volcado `vmaBuildStatsString` al diagnóstico del OOM (antes del assert, con `fsync`) y una muestra periódica a la telemetría con presupuesto acotado. Incluir el comando `GpuMemDumpVis.py` en el procedimiento de lectura del punto 8.
3. **E3:** confirmar que la traza 5b registra cada `JoinOverlap` con el tamaño final y los bytes absorbidos.
4. **Usuario, a través del orquestador:** confirmar si el NVK del NRO se compila en el proyecto (punto 4).
5. **Detrás del 10:** valorar herdtools7 y Lasagne para B1, y Eden como referencia para expulsar buffers sucios.
