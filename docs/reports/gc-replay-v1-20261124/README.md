# Primera entrega del replay PC 5b/v1

Base: [E3 b073777a](https://github.com/aignis/mele-nx2/commit/b073777ada080e4c5dcaf95dca47cbad71a53d59).
Transporte: [E2 b818f2bf](https://github.com/aignis/mele-nx2/commit/b818f2bf5601a1baabea5d3cf4fc1689396ef0c7).
Rama aislada: `e1/gc-trace-replay-v1`, en el worktree WSL existente.

Resultado: lector y replay contable verificables; NO hay todavía reproducción
independiente de la selección ni calibración. El esquema v1 no proporciona todos los
inputs del selector ni su vinculación al contenedor. Los campos que necesita E3
están en [NEEDED-FROM-E3.md](NEEDED-FROM-E3.md). No se modifica ningún hook, política,
NRO, corpus, integration/me1 ni raíz Windows. No se ejecuta ME1.

## Qué se comprueba

`tools/read_gc_trace.py` es el decodificador de E2, byteidéntico al blob
`5223cb87a4261b377d5dac278f839e6700b018a8` del commit indicado. Se importa su
`iter_trace`; no se duplica su parser ni CRC en el replay. El escritor de fixtures
solo existe en el banco de pruebas y usa sus constantes de framing.

`tools/replay_gc_trace.py` decodifica con `struct` los eventos v1 y reconstruye el
inventario de buffers/imágenes, sus tamaños, destrucciones y exposición DMA heredada
por JoinOverlap. Por cada grupo GC/tick coteja la lista ORDENADA de IDs expulsados
de GC_DECISION con BUFFER_DESTROY posteriores del mismo tick y suma los tamaños del
inventario en lugar de reutilizar GC_DECISION.bytes como bytes de destrucción.
Comprueba las omisiones y las contradicciones con DMA conocidas, sin inferir otros
bits de suciedad. FIRST_USE valida identidad; no se interpreta como todos los usos.

El contador de bytes es el tamaño lógico Buffer.SizeBytes del contrato de E3,
NO memoria física devuelta por VMA. Las muestras VMA_HEAP y OOM_REQUEST se exponen,
pero no demuestran el pico OOM. Un GC sin candidatos no aparece en v1; tampoco se
pueden separar varias llamadas GC dentro del mismo tick. La salida declara siempre
`policy_replay_ready=false`, `calibrated=false`; `--require-policy` falla explícitamente.

El replay exige RUN_BEGIN inicial, seq interior consecutivo módulo 65536, ticks sin
retroceso, END final (record_count incluye END en esta fixture), pérdidas cero,
identidades vivas y correspondencia de bytes. E2 valida CRC, framing, unicidad de
tickets y footer; el replay añade cobertura de tickets 1..N y contadores/bytes del
status terminal sin pérdidas/errores. Los tickets de E2 pueden llegar desordenados:
NO se ordenan los eventos ni se exige monotonía a los tickets del transporte.
Cada sesión concatenada se verifica separadamente. Sin footer o END se rechaza.
Un footer legible no demuestra por sí solo el éxito del fsync posterior del propio
footer; se mantiene la calificación no calibrada.

## Vinculación de PRUEBA, explícita y pendiente de E3

El esquema E3 describe un stream propio (cabecera 32 B + registros 32 B), mientras
E2 transporta payloads opacos de hasta 4096 B. Ninguno define el mapeo entre ambos.
Esta fixture, SOLO para ensayar el lector, usa kind `0x5b01` para todos los frames:
primer payload = cabecera E3 de 32 B con submit=0; cada payload siguiente = un
registro E3 de 32 B con submit igual a su tick. Cada frame E2 tiene CRC real y su
propio ticket, independiente de seq interior. RUN_BEGIN type=0 está dentro del
payload, nunca se usa como kind=0 del transporte (E2 lo prohíbe).

El usuario selecciona esta vinculación mediante `--stream-kind 0x5b01`; no se
reconoce automáticamente ni se atribuye ese kind al productor de E3. El modo sin
esa opción lee un stream E3 crudo. Los campos se empaquetan sin alineación nativa,
con padding final cero hasta 24 B. El offset 28 de cabecera se escribe cero y no se
interpreta; el build_crc contradictorio del texto no se inventa. Estas elecciones,
el recuento END y la relación submit/tick requieren confirmación de E3 antes de
leer una traza de consola. No se propone esta fixture como formato final acordado.

## Resultado verificable

Fixture sintética con 24 eventos, dos GCs, creación/uso de buffers e imagen,
solapamiento con herencia DMA y omisiones por DMA/suciedad GPU:

| Tick | IDs GC_DECISION | IDs BUFFER_DESTROY | Bytes declarados | Bytes reconstruidos |
|---|---|---|---|---|
| 200 | 11 | 11 | 65536 | 65536 |
| 400 | 12 | 12 | 65536 | 65536 |

Se omiten 262144 B por cada GC. Pico lógico de recursos 462848 B; al END quedan
262144 B lógicos. Estos números NO son mediciones de consola.

Control negativo obligatorio: solo se cambia GC_DECISION del primer GC de id 11 a
id 12, ambos vivos de 65536 B. Se mantienen bytes, eventos de destrucción y status,
y se recalcula el CRC. El decodificador E2 lo acepta; el replay lo rechaza por IDs
`recorded=[12], destroyed=[]`. No es un rechazo por corrupción de contenedor.

Control de límite del esquema: si se intercambian coherentemente ambos IDs tanto
en GC_DECISION como en BUFFER_DESTROY de los dos GCs, pasa el cotejo contable. Esto
demuestra por qué NO equivale a reconstruir el selector. No se oculta este control
ni se proclama una predicción independiente a partir del resultado del propio GC.

El banco tiene 25 pruebas: fixtures positivas cruda/encapsulada, dos sesiones,
tickets E2 desordenados, rollover de seq interior, sustitución coherente sin
certificación de política, OOM no calibrado; rechazos de víctima/bytes incorrectos,
secuencias interior/transporte, ausencia END/footer, truncamiento, CRC, contadores,
pérdidas, DMA heredada, omisiones incoherentes y binding incorrecto.

## Reproducción

Desde la raíz del worktree WSL:

```sh
python3 scripts/test_gc_replay.py /home/icasula/e1-gc-replay-v1-20261124
python3 tools/replay_gc_trace.py /home/icasula/e1-gc-replay-v1-20261124/valid.bin --stream-kind 0x5b01
python3 tools/read_gc_trace.py /home/icasula/e1-gc-replay-v1-20261124/wrong-victim-same-bytes.bin
python3 tools/replay_gc_trace.py /home/icasula/e1-gc-replay-v1-20261124/wrong-victim-same-bytes.bin --stream-kind 0x5b01
# Último comando: exit 2 por IDs, con CRC y contenedor válidos.
```

Evidencia pequeña versionada en este directorio: fixture válida, fixture negativa,
resultados de tests/CLI y hashes. Las demás fixtures (incluido rollover) permanecen
en `/home/icasula/e1-gc-replay-v1-20261124/`; log de ejecución junto al banco.

## Siguiente paso

E3 debe cerrar el binding y proporcionar los inputs enumerados. Después se podrá
implementar el selector independiente y contrastar IDs, orden y bytes sin consumir
GC_DECISION como oráculo. Solo tras ese cierre y una traza de consola completa,
sin pérdidas y con política/build/run fijados, procederá calibrar la política y,
si hay OOM, el pico físico; no se comparan políticas todavía.
