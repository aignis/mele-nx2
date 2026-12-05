# Camino crítico del NRO 10 (24-11-2026)

Lista corta de lo que tiene que estar cerrado para construir, desplegar y leer el NRO 10. No sustituye a `docs/seguimiento-multicore-gc.md`: solo recoge lo que bloquea el 10.

Estado tomado del hilo del orquestador y de `.relevo/decisiones.md` hasta la #605 (17:13).

**Corrección del auditor (24-11, 19:15).** Este cambio sustituye a las versiones anteriores en dos puntos:

1. **Criterio del punto 1.** "GPU real" significaba ejecución Vulkan real (VMA + driver conforme), no GPU física. **lavapipe basta para cerrar el punto 1.** La RTX 2080 Ti no se parece más a NVK en la Switch que lavapipe. Portar el banco del GC a Windows para usarla queda opcional y fuera del camino crítico del 10. La validación en el dispositivo de destino es la ejecución en consola, con el interruptor del GC en la SD (#606). Lo que sí se añade es la regresión de contenido DMA en lavapipe (ver punto 1).
2. **Apuesta.** Ha de mantener las dos hipótesis de crecimiento de la caché (sostenido o pico de fusión) hasta que la traza decida entre ellas. No se debe estrechar a "pico de `JoinOverlap`": la pista de upstream (#5047) es una pista, no una prueba.

**Objetivo del 10:** una sola ejecución en consola que responda dos preguntas. ¿Pasa la cartela narrativa donde caen 07, 08 y 09? Si vuelve a caer, ¿por qué: el GC llega tarde, no hay nada que liberar, o el OOM está fuera de los buffers?

**Contenido del 10:** 09 (5a78fcad), más la telemetría dedicada 97bc1794, más los puntos 1–5b de abajo. El guest sigue en un núcleo y render y audio van aparte, como en 09.

## Apuesta actual

El orquestador debe poner esta apuesta en una línea al principio de cada resumen, y cambiarla en cuanto un resultado la desmienta.

- **Qué creemos:** el crash tras la cartela es el mismo OOM de 08 (`ErrorOutOfDeviceMemory` en `buffer.cpp:89`, hilo GpuCommandProcessor), causado por la caché de buffers. Quedan abiertos dos mecanismos, y la traza 5b debe distinguirlos:
  - **A. Crecimiento sostenido:** buffers viejos que nadie libera se acumulan sin GC. El GC limpio del 10 **debería ayudar**: habría bytes limpios elegibles antes del OOM y el pico bajaría con el GC activo.
  - **B. Pico de fusión:** en un `JoinOverlap` grande, el reemplazo (`new_size`) convive con lo absorbido (suma de `overlap_size`) hasta su liberación diferida. Es la pista de upstream (#5047). El GC limpio **apenas lo evita**. La firma en la traza es un OOM justo tras un `BUFFER_CREATE` de reemplazo, con `new_size` + absorbidos vivos ≈ hueco que faltaba. Si es B, la solución es otra: liberar antes lo absorbido, limitar el tamaño de las fusiones o partirlas.
  - **Cómo se distingue en una ejecución:** se compara el pico con el GC activo y con el GC desactivado (interruptor de la SD) y se mira qué evento precede al OOM. Si el GC activo no cambia el momento ni el tamaño del pico y el OOM sigue a una fusión, es B.
- **Qué lo desmentiría:**
  - un OOM con `total_used_memory` < 1 GB;
  - asignaciones Vulkan vivas cerca del máximo;
  - una petición mayor que el hueco libre más grande;
  - casi todos los bytes inelegibles por suciedad o DMA.

  En esos casos el problema son las imágenes, el número de objetos, la fragmentación o una política demasiado estricta, no el umbral del GC.
- **Experimento que lo decide:** una ejecución del 10 con el GC limpio, la telemetría y la traza (5 y 5b), leída con la tabla de `20261124-multicore-gc-g4-respuestas.md` §3.
- **Si el 10 pasa la cartela:** la apuesta queda confirmada y lo siguiente es medir el rendimiento con el mismo binario.
- **Si vuelve a caer:** la traza y el simulador (5b) dicen si fue A o B, qué política habría bastado, o si ninguna política de buffers lo habría evitado.
- **Línea para los resúmenes:** "Creemos que el OOM es de la caché de buffers, por crecimiento sostenido (A) o por pico de fusión (B); el 10 lo decide con la traza y el interruptor del GC".

## Puntos

| # | Punto | Dueño | Estado | Hecho cuando |
|---|---|---|---|---|
| 1 | GC limpio en `OnSubmit` | E3 | En curso, sobre a51363f2 (#604) | Ver 1 |
| 2 | Parada con diagnóstico ante fallo de creación | E1 | Asignado 17:10 | Ver 2 |
| 3 | Cierre ABI (#426/#574) | E1 | Asignado, en cola detrás de 2 | Ver 3 |
| 4 | `Context::drain()` con callbacks normales y prioritarios | E2 | Asignado 17:10, ampliado 17:13 | Ver 4 |
| 5 | Telemetría de GC y memoria | E2 | Asignado 17:10 | Ver 5 |
| 5b | Traza de asignaciones y simulador de GC | Propuesto: traza E3, simulador ejecutor libre | **Propuesta, sin asignar** | Ver 5b |
| 6 | Composición del NRO 10 | **Sin dueño formal** (09 lo compuso E2) | Pendiente de 1–5 | Ver 6 |
| 7 | Revisión única y despliegue | Investigador, E4 | Pendiente de 6 | Ver 7 |
| 8 | Prueba en consola y lectura | Usuario, E4, Investigador | Pendiente de 7 | Ver 8 |

Cada punto sigue el ciclo: entrega con commit, revisión independiente, **ACEPTADO**. Un punto sin ACEPTADO no entra en la composición.

### 1. GC limpio en `OnSubmit` (E3)

Una víctima solo es elegible si se cumple todo esto (`20261124-multicore-gc-g4-respuestas.md` §1):

- `IsRegionGpuModified` es falso en todo el rango y no hay intersección con `gpu_modified_ranges`.
- No tiene exposición posible a DMA/BDA.
- No se solapa con ninguna imagen GPU-modified ni con una descarga pendiente.
- Se cumple `!is_picked` y se está en `prepare_depth==0`.

Además:

- Al expulsar se llama a `MarkRegionAsCpuModified` inmediatamente.
- Las víctimas no elegibles se saltan antes de consumir `max_deletions`.
- El recorrido del LRU tiene un tope.

Hecho cuando:

- Hay pruebas con Vulkan real (VMA + lavapipe basta) de que se conservan tanto una víctima expuesta a DMA como una con escritura GPU pendiente.
- **Regresión de contenido DMA:** la memoria guest tiene un patrón y la GPU escribe otro por la ruta productora `uses_dma`. Se fuerza `JoinOverlap` y luego el GC por `OnSubmit`. El reemplazo sobrevive y **todos sus bytes coinciden con lo escrito por la GPU**. El control negativo, sin propagar `dma_exposed`, tiene que fallar.
- `prepare_depth`: basta la prueba de host con adaptador de b976be2a, con su límite documentado (sin el recorrido Draw/Dispatch completo en Switch). Ese recorrido lo cubre la ejecución en consola.
- No hace falta GPU física. La ejecución en la RTX 2080 Ti queda opcional, detrás del 10.
- Un buffer limpio expulsado se reconstruye byte a byte **aunque el hash guest no cambie**.
- Los bytes expulsados, omitidos y comparados se cuentan por separado.
- El informe separa lo que cubre el banco f952 de lo que depende del `drain()` oficial (punto 4).
- Revisión ACEPTADO.

### 2. Parada ante fallo de creación (E1)

Rama aislada sobre a51363f2, con un overlay separado del de E3 (#604). Comportamiento esperado:

- **Fallo VMA:** `t8_oom_report` con el `VkResult` real, `fsync` y parada antes de retornar.
- **Fallo BDA:** causa propia, liberación única de la asignación nueva y parada.

Hecho cuando:

- Ambos fallos se han inyectado por separado, y en cada caso el diagnóstico es legible tras la parada.
- Cero publicación o uso del ID, cero reintentos y cero doble destrucción.
- Revisión ACEPTADO.

### 3. Cierre ABI (E1)

Hecho cuando:

- Hay inventario de los `.o` y de los miembros `.a` efectivamente enlazados, con su procedencia y las cabeceras de layout.
- Hay controles negativos con un miembro ambiguo y con un objeto desconocido.
- El mapa y el ELF finales cuadran con el inventario.
- Revisión ACEPTADO.

**Riesgo:** va en serie detrás de 2 con el mismo dueño. Si 2 se alarga, valorar pasar 3 a otro ejecutor.

### 4. `Context::drain()` (E2)

Antes de devolver el control al guest:

- Cierra la producción del CP y espera a la GPU.
- Ejecuta los callbacks normales pendientes hasta el corte.
- Espera a que el contador de operaciones prioritarias **completadas** alcance las enviadas hasta ese corte, incluida una ya extraída que siga copiando.
- Un CP parado con trabajo incompleto se trata como error, no como drain completo.
- Nunca espera desde el propio worker ni bajo un mutex que necesite el callback.

Hecho cuando:

- Una prueba retiene por separado un callback normal con su tick ya terminado y una operación prioritaria ya extraída. En los dos casos `drain()` espera y los bytes guest son correctos al retornar.
- Cubre también los casos de CP parado, teardown y GC de buffers con cero víctimas, sin deadlock.
- Revisión ACEPTADO.

Aplica aunque el GC de buffers quede desactivado: el agujero ya existe en 09 con el GC de texturas.

### 5. Telemetría de GC y memoria (E2)

Commit separado sobre 97bc1794. Series por run y por submit, no solo totales:

- GC en seco independiente del umbral: bytes limpios elegibles y bytes recientes, por tramo de antigüedad.
- Bytes omitidos por motivo (sucio, DMA, imagen, reciente) y bytes realmente liberados. Cuántos GC agotan `max_deletions`.
- Bytes de buffers y de texturas, y crecimiento por `JoinOverlap`.
- Pipelines con `uses_dma` y bytes expuestos.
- VMA por heap: bytes en bloques, bytes asignados y mayor hueco libre, frente al tamaño de cada heap.
- Asignaciones Vulkan vivas frente a `maxMemoryAllocationCount`, separadas de las subasignaciones de VMA.
- En el OOM: tamaño pedido frente al mayor hueco libre.

Hecho cuando:

- El coste del muestreo está medido.
- Una prueba demuestra que las muestras llegan al fichero **después del arranque**. Es justo lo que falló en 09 (`valid=0 frames=0`).
- La interfaz de contadores está acordada con E3, sin duplicar su selección de víctimas.
- Revisión ACEPTADO.

### 5b. Traza de asignaciones y simulador de GC (propuesta)

Sirve para que **una sola ejecución en consola permita probar en el PC decenas de políticas de GC en segundos**, en lugar de un NRO y una prueba en consola por cada variante. No necesita renderizar ni QEMU: la pregunta del 10 depende solo de qué se crea, de qué tamaño, cuándo se usa y cuándo se destruye.

**Traza (en el NRO 10).** Registros binarios de tamaño fijo con estos eventos:

- creación y destrucción de buffers e imágenes, con id, dirección, tamaño, uso y si la asignación es dedicada;
- primer uso de cada buffer en cada tick;
- `JoinOverlap`, con los ids absorbidos y el tamaño final;
- cada GC, con umbral, víctimas, omitidas por motivo y bytes liberados;
- el OOM, con la petición;
- cada N submits, las estadísticas de VMA por heap y las asignaciones vivas.

Implementación:

- Se escriben por el sink preabierto de 97bc1794, con presupuesto fijo y **contador de registros perdidos**.
- Los ganchos van en el overlay de `buffer_cache` y `texture_cache`, que ya toca E3. Así no hay un tercer overlay pisando los mismos ficheros.
- E2 solo expone el sink.

**Simulador (en el PC).** Reproduce la traza contra un modelo de la caché: umbrales de 1 y 2 GB, antigüedad de 160 y 80 ticks, `max_deletions`, LRU, buffers sucios, DMA e imágenes. Permite variar:

- el umbral;
- la antigüedad mínima;
- la omisión de buffers sucios;
- la exclusión por DMA;
- la cuota.

Hecho cuando:

- **Calibración:** reproduciendo la traza real con la política que llevaba el 10, el simulador obtiene las mismas decisiones de GC que quedaron registradas (víctimas y bytes por GC) y el mismo pico de bytes en el punto del OOM. Si no coinciden, el modelo no vale y hay que corregirlo antes de usarlo.
- La traza llega hasta el final de la ejecución con cero pérdidas, o con las pérdidas contadas y acotadas.
- Hay un informe por política con el pico de memoria y el margen frente al punto del OOM.

**Límites:** no modela la fragmentación interna de VMA; se aproxima con las estadísticas reales registradas. La política ganadora se confirma en consola con el interruptor de la SD (punto 6).

**Coste estimado:** uno o dos días en total. La traza se solapa con el punto 5 y debe entrar en el 10. El simulador se puede escribir mientras se compone y se prueba el 10: no bloquea el despliegue, pero sí la lectura si el 10 vuelve a caer.

### 6. Composición del NRO 10 (dueño por asignar)

Hecho cuando:

- Están compuestos 09, 97bc1794, los puntos 1–5 y la traza de 5b.
- Los overlays de E1, E3 y E2 aplican juntos sobre `buffer.cpp`, `buffer_cache.cpp` y `backend.cpp` sin pisarse, y se ha comprobado el código generado final.
- Pasan `check_nro` y la auditoría ISA (0 MRS TPIDR_EL0).
- Hay manifiesto con SHA y build_id.

**Decisión pendiente:** si el 10 lleva un interruptor en la SD para desactivar el GC. Lo recomiendo: permite hacer el A/B con el mismo binario si la primera ejecución no es concluyente.

### 7. Revisión y despliegue

Una sola revisión independiente del Investigador (#581). E4 sube por FTP en cuanto haya `check_nro` e ISA PASS, con verificación de tamaño y SHA (#593). La puerta QEMU corre en paralelo.

### 8. Prueba en consola y lectura

El usuario ejecuta el NRO hasta pasar la cartela o hasta el fallo. E4 recupera los logs (telemetría, fatal, OOM) con manifiesto. El Investigador los lee con la tabla de `20261124-multicore-gc-g4-respuestas.md` §3.

Antes de interpretar, comprobar que hay `PROFILE valid=1` y `frames>0`, y que las series de memoria llegan hasta el final.

## Fuera del camino crítico

Estos frentes avanzan solo si no quitan revisión ni ejecutor a los puntos 1–8:

- B1 (inventario global, ELF final, coste de las 581.337 DMB).
- B2/B3: controles positivos y el criterio de 10⁹ iteraciones.
- Recuperación y reintento de G4.
- Multicore guest.
- Optimización de FPS.

## Reglas para el orquestador

1. Antes de cerrar cada turno, revisar esta lista: **ningún punto sin dueño** y ninguno parado sin motivo anotado.
2. Cada BLOQUEADO de una revisión genera en el mismo turno una tarea con dueño, línea exacta y criterio de cierre.
3. Una decisión que deja de ser cierta se retira o se sustituye en ese momento, como se hizo con la #600 y la #603.
4. Prioridad del revisor: primero las revisiones de los puntos 1–5, después B1.
5. Al cerrar cada punto, actualizar su fila aquí y en el seguimiento, con enlace al commit.
6. Auditoría externa antes de componer el 10 y después de la prueba en consola.
7. **Revisiones por hito, no por microdelta.** Un punto se revisa cuando su dueño lo da por completo, con todas sus pruebas. Si hay que corregir algo de la revisión, el dueño lo arregla y entrega, y solo se revisa ese delta.
8. **Seguimiento en lotes:** como mucho una actualización cada 30–60 minutos, o al cerrar un punto de esta lista. Nada de un commit documental por cada mensaje.
9. **Trabajo en paralelo limitado:** el Investigador no empieza revisiones fuera del camino crítico mientras haya un punto 1–5b esperándole.
10. **Menos permisos:** pedir al usuario que autorice las rutas y los comandos `wsl` habituales del equipo, para que las aprobaciones no llenen el contexto del orquestador.

## Por qué no un emulador completo QEMU + shadPS4 (por ahora)

- Exigiría un puente ARM64 (QEMU) ↔ x86 (`switch_videocore` sobre la RTX 2080 Ti) con memoria compartida e IPC: varios días de dos ejecutores.
- No reproduciría con fidelidad el OOM: la memoria unificada y NVK de la Switch frente a la memoria discreta y el driver propietario del PC dan otros heaps, otras alineaciones y otro límite de asignaciones.
- Tampoco los fallos de orden de memoria, porque QEMU sobre x86 es TSO.
- La traza y el simulador de 5b responden la pregunta del 10 por una fracción del coste.

Tendría sentido más adelante, cuando el cuello de botella sea ver errores visuales en escenas jugables y subir NROs por FTP sea lo que más frena.

## Configuración a revisar (decisión del usuario)

- E2 lleva los puntos 4 y 5 con `gpt-6.1-sol` a effort `medium` y respaldo `deepseek-v4-flash`. Para el `drain()`, subir el effort a `high`, poner un respaldo más fuerte o pasar el punto 5 a otro ejecutor.
- El respaldo del orquestador cambia de familia de modelo (`claude-sonnet-5-5-high`). Conviene un respaldo de capacidad equivalente.
