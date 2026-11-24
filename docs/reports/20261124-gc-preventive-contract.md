# Contrato por submit del GC preventivo de buffers (NRO 10)

Contrato de contadores que el GC preventivo publica por submit (por `OnSubmit`, un tick).
Unidad de tick: `gc_tick` se incrementa una vez por `OnSubmit`. Commit de la implementación
del filtro: f8588dd9 (+ el commit de propagación de `dma_exposed` en JoinOverlap); la
telemetría que lo transporta es la traza 5b (esquema v3 aparte: docs/reports/20261124-gc-5b-schema.md).

## 1. Antigüedad (age)

- Unidad: ticks enteros; edad(buffer) = `gc_tick - buffer.lru_tick`.
- Umbral de elegibilidad: `ticks_to_destroy = min(aggressive ? 80 : 160, gc_tick)`
  (`aggressive` = `total_used_memory >= critical_gc_memory`, o forzado en test).
- Se publica: bytes por tramo de antigüedad, y bytes inelegibles por ser recientes
  (edad < umbral). Un tick es una llamada al GC, sin equivalencia fija con frames o segundos.

## 2. Elegibilidad (eligibility)

- Elegible = `lru_tick <= gc_tick - ticks_to_destroy`.
- Se publica: número y bytes de víctimas elegibles; y `eligible_clean_bytes` (barrido en
  seco cada N submits aunque `total_used_memory` esté por debajo del umbral), para decidir
  si un umbral más bajo habría tenido algo que liberar.

## 3. Omisiones por motivo (omissions by reason)

Por cada víctima elegible no expulsada, el motivo y los bytes (unidad: bytes):
- `gpu_modified_tracker`: `IsRegionGpuModified(cpu, size)` verdadero (escritura GPU pendiente).
- `gpu_modified_range`: `gpu_modified_ranges` interseca el rango.
- `cpu_modified`: `IsRegionCpuModified(cpu, size)` verdadero (escritura guest desde la build).
- `dma_exposed`: marca persistente del buffer tocado por la ruta `uses_dma`.
- `image_overlap`: imagen GPU-modificada solapada (`HasGpuModifiedImageInRegion`).
- `is_picked`: referencia viva de una resolución en curso.

Las omisiones se descuentan antes de `--max_deletions`: no gastan cuota.

## 4. Bytes liberados (freed bytes)

- Unidad: bytes de víctimas limpias expulsadas (`DeleteBuffer`). Máximo por submit:
  `max_deletions` = 64 forzado / 64 agresivo / 32 normal, con tope de 512 candidatos
  recorridos en el LRU.

## 5. DMA

- Unidad: número y bytes de buffers marcados `dma_exposed` por submit (buffer absorbido por
  `JoinOverlap` hereda la marca). Un buffer `dma_exposed` se trata como sucio siempre.
- La contabilidad de cada fusión (absorción lógica JOIN_OVERLAP y liberación física
  BUFFER_DESTROY diferida, suma absorbida, cobertura final y orden para observar el pico)
  está en el esquema 5b v3 (docs/reports/20261124-gc-5b-schema.md).

## 6. Reconstrucción de un limpio

- Al expulsar un limpio se marca `MarkRegionAsCpuModified(cpu, size)` inmediatamente; la
  resubida posterior re-sube los bytes exactos del guest aunque el hash del DirtyScanner no
  cambie. Bytes comparados se publican aparte (unidad: bytes).

## Binding implementado de lectura y fatal

Cabecera C, unidades, cadencia exacta, tramos, ejemplo decodificado y binding al
diario de E2: [contrato de entrega](20261124-gc-submit-fatal-binding.md).
El reloj es una llamada a RunGarbageCollector; no debe convertirse directamente
a frames ni a tiempo de pared. El barrido seco es cada 32 llamadas, incluida 0.
