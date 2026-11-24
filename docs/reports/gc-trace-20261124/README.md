# Traza 5b del banco GC preventivo (evidencia para E1/E2)

Traza binaria real emitida por el banco host (lavapipe + VMA real) con los productores
de E3 (commit 9cd7b308, overlay `scripts/t8_gc_trace_overlay.py`) a través del sink
b818f2bf. Cubre una fusión JoinOverlap (caso D del banco) y un GC preventivo forzado.

## Contenido

- `trace.bin`: 161 200 B, sobre del sink b818f2bf. Decodificar con
  `python3 tools/read_gc_trace.py docs/reports/gc-trace-20261124/trace.bin`.
- `trace-verify.json`: resultado de `scripts/t8_gc_trace_verify.py` (PASS).

## Lo que prueba

- 2206 eventos, secuencia contigua 1..2206, sin pérdidas (attempted=accepted=written=2206,
  dropped_*=0, queued=0) y estado terminal final=1.
- Kinds presentes: BUFFER_CREATE(2), BUFFER_DESTROY(3), LRU_UPDATE(4), JOIN_OVERLAP(5),
  GC_BEGIN(6), CANDIDATE_STATE(7), GC_DECISION(8), GC_END(9), DMA_MARK(10).
- Fusión: new_id=6 absorbe overlap_id=5; suma absorbida (overlap_size=65536) ≠ cobertura
  final (new_size=131072); orden CREATE(new) < JOIN < DESTROY(absorbed), de modo que el
  pico (new_size + overlap_size) es reconstruible sin doble descuento.
- GC: gc_id=1, flags=3 (force+aggressive), 512 candidatos recorridos, 512 decisiones, y el
  lru_tick de cada CANDIDATE_STATE coincide con el flujo LRU_UPDATE previo (input del
  selector antes de leer la víctima, testigo f5373220).

## Reproducción

```
T8_BUILD_JOBS=2 python3 scripts/t8_gc_preventive_test.py <dir-ext4-nuevo>
python3 scripts/t8_gc_trace_verify.py <dir>/run
```

La traza se emite en `<dir>/run/trace.bin` al ejecutar el banco con `-DT8_GC_PREVENTIVE`.
