# Simulador PC 5b/v3: primera discrepancia del banco

Esquema/productores: [9cd7b308](https://github.com/aignis/mele-nx2/commit/9cd7b308d25565965734a996daff307df9a10f03).
Traza original: [769f229e](https://github.com/aignis/mele-nx2/commit/769f229ea28b963cc5127e26af59e2f70b29ae50).
Sobre/lector E2: [b818f2bf](https://github.com/aignis/mele-nx2/commit/b818f2bf5601a1baabea5d3cf4fc1689396ef0c7).
Rama aislada `e1/gc-trace-replay-v3`. La traza original permanece intacta:
161200 B, SHA256 `4d0532f35473968b86abab6b77bc043ed2b32a5a374142f939f0b846c635f966`.

**Primera discrepancia: GC_END, seq=2201, submit=0, gc_id=1.** El selector predice
512 candidatos procesados y 513 callbacks como máximo (incluido el callback que
comprueba el límite y debe parar); el contador registrado es 585. Las 512 decisiones
individuales y las víctimas/bytes coinciden exactamente. El resultado global se
mantiene discrepante, EXIT=2: no se normaliza el contador para hacer pasar la traza.

## Comparación por pasada, calculada antes de consultar las decisiones

| Campo, GC 1 | Calculado | Registrado |
|---|---|---|
| flags / age / quota / scan_limit | 3 / 0 / 64 / 512 | iguales |
| Entradas LRU elegibles al comenzar | 585 | reconstruidas de CREATE/LRU/JOIN |
| CANDIDATE_STATE y decisiones comparadas | 512 | 512 |
| Víctimas (id, generación, bytes) | (2,3,65536), (71,72,32768) | idénticas |
| Víctimas / bytes expulsados | 2 / 98304 | 2 / 98304 |
| Omitidos / bytes omitidos | 510 / 16941056 | 510 / 16941056 |
| Callbacks recorridos | 513 | 585 |
| Stop reason declarado | 1 (límite) | 1 |

Los inputs efectivos de GC_BEGIN, seq 1176, son total_used_memory=1338421248,
min_gc_memory=6270450893, critical_gc_memory=9706424730, ticks_to_destroy=0,
max_deletions=64, scan_limit=512 y flags=3 (force+aggressive). El modo force permite
el GC bajo el umbral. No se reemplaza total_used_memory por la suma del inventario:
es una métrica de otra amplitud y no tiene por qué coincidir con buffers trazados.

`tools/replay_gc_trace_v3.py` mantiene identidades (id,gen), inventario y LRU. En
GC_BEGIN fija la cola elegible desde el LRU previo y el corte de edad. En cada
CANDIDATE_STATE comprueba el siguiente elemento de esa cola y lee el bitmask previo;
calcula omit/evict, bytes y cuota y retira lógicamente la víctima ANTES de leer
GC_DECISION. Solo entonces compara con ese resultado esperado. GC_DECISION no
modifica LRU, cuotas, memoria ni elegibilidad. Se verifican todos sus campos, no
solo la suma de bytes. GC_END también es únicamente resultado esperado.

Por omisiones no se consume cuota. El modelo detiene al primer callback que supera
scan_limit; ese callback carece de CANDIDATE_STATE. Por eso son 512 candidatos
procesados y 513 callbacks, no una petición de procesar el candidato número 513.
La alternativa --lru-mode runtime-f952 respeta el no-op de Touch con tick igual;
el modo predeterminado sigue el desempate por seq del v3. Ambas producen el mismo
resultado en esta traza (cada identidad tiene aquí un único LRU_UPDATE). Esa opción
solo afecta a Touch; ninguna replica el bug de ignorar el retorno de parada.

## Reproducción compilada del contador 585

No se ha cambiado producción. `tests/t8_gc_lru_stop_probe.cpp` incluye el header
f952 REAL, cuya identidad byte a byte y SHA se conservan en source-provenance.json.
Inserta 585 entradas y usa un callback bool que pide parar al superar 512:

- compilación clang++-19, C++23, O2: EXIT=0;
- ejecución del header original: 585 callbacks, 73 retornos true, EXIT=1;
- para respetar la parada se esperaban 513 callbacks y un único retorno true.

En common/lru_cache.h, RETURNS_BOOL compara `std::invoke_result<Func,ObjectType>`
(el trait) con bool en lugar de consultar su type. El probe acredita que esa
comparación da 0 y que la forma con invoke_result_t da 1. Así ForEachItemBelow
ignora los retornos true: procesa 512 candidatos, sigue invocando el callback
sobre los 73 restantes y termina al agotar el LRU. El guard de clean_up conserva
las víctimas correctas, pero no impone el límite de recorrido prometido.
El conteo y el resultado de la traza quedan reproducidos con el header sin editar.

El test anterior del candidato limpio después del límite puede pasar porque ese
candidato no llega a clean_up; no demuestra que el LRU dejase de recorrer entradas.
Este hallazgo aporta evidencia nueva sobre esa garantía del punto 1. No se
propone ni se valida aquí un parche productivo, ni se atribuye sin comprobarlo al
ELF exacto del NRO 10. Pendiente revisión de E3/Investigador.

## Control negativo: ID esperado distinto, mismos bytes

En una COPIA se cambia solo la identidad de la primera víctima esperada
GC_DECISION, seq=1182: (id=2,gen=3) → (id=4,gen=5). Ambos buffers existen en el
estado previo y tienen 65536 B. Se mantienen decision=1, reason=0, bytes=65536,
inputs CANDIDATE_STATE, configuración, LRU, destrucciones y resto de eventos.
Se recalcula exclusivamente el CRC del frame modificado.

El lector E2 acepta sobre y CRC. El simulador falla primero en seq=1182:
calculado (2,3,65536), esperado alterado (4,5,65536), EXIT=2. Las 512 predicciones
y la serie física completa son idénticas a las del original. Se acredita que el
oráculo no alimenta la selección ni las actualizaciones de estado.

Hay además una copia diagnóstica que cambia SOLO GC_END.candidates 585→513,
con CRC recalculado. En ella toda la comparación pasa, EXIT=0. Este control
comprueba que no queda otra discrepancia oculta, pero NO sustituye ni corrige la
traza original y NO es evidencia de un arreglo del runtime.

## Contabilidad física: restas solo en BUFFER_DESTROY

Los bytes se suman en BUFFER_CREATE. JOIN_OVERLAP y la expulsión calculada quitan
entradas del LRU, pero tienen delta físico CERO. Solo BUFFER_DESTROY resta bytes,
validando identidad, causa y tamaño. No se agrupan sus ticks con el tick del GC.
La reutilización del índice 2 se distingue por su nueva generación 587.

| Hito | Bytes de buffers trazados vivos |
|---|---|
| CREATE del reemplazo 6:7, seq 15 | 524288 |
| JOIN que absorbe 5:6, seq 16 | 524288 (sin resta) |
| GC_BEGIN seq 1176 | 19496960 |
| GC_END seq 2201, dos expulsiones decididas | 19496960 (sin resta) |
| DESTROY absorbido 5:6, seq 2202 | 19431424 |
| DESTROY víctima 2:3, seq 2203 | 19365888 |
| DESTROY víctima 71:72, seq 2204 | 19333120 |
| CREATE reconstrucción 2:587, seq 2205 | 19398656 |

Pico de buffers trazados=19496960 B; final=19398656 B, 584 identidades físicas
vivas, cero retiros pendientes de destroy. Fusión local: tamaño nuevo=131072,
absorbido=65536, coexistencia local=196608 B; el absorbido no se descuenta en JOIN.
La serie completa está en physical-ledger.json. Los tests sintéticos independientes
comprueban también un destroy retrasado varios submits y una fusión sin doble resta.

Las unidades son BUFFER_CREATE.size, es decir tamaño solicitado del buffer cache,
no toda la asignación/bloque VMA, su alineación, recursos no instrumentados ni
presupuesto del driver. No se presenta este pico como pico VMA/OOM de la consola.
La calibración física global/OOM final sigue dependiendo de esa traza y sus muestras.

## Sobre, integridad y alcance del banco

Se reutiliza sin cambios tools/read_gc_trace.py de E2 (CRC y contenedor).
Hay 2206 eventos, tickets 1..2206, attempted=accepted=written=2206, pérdidas,
errores y queued=0, footer final=1. Se verifican tamaños y reservados v3.
El v3 define la reconstrucción en orden de ticket; no se modifica el orden del
fichero. Este banco no demuestra orden causal de productores arbitrarios futuros.

El transporte del banco es el pequeño escritor host de E3 en
tests/t8_gc_preventive_test.cpp, no el sink runtime E2: deja bytes_accepted y
bytes_written a cero y cierra con fflush/fclose sin fsync. Los frames de datos
ocupan realmente 160896 B, fichero completo 161200 B. `--bank-fixture` acepta
explícitamente SOLO esa excepción con la identidad de banco conocida, deja una
advertencia en el resultado y no certifica esos contadores ni durabilidad. Sin
la opción la traza se rechaza por los contadores. La validación CRC, tickets,
pérdidas, conteos y footer NO se relaja. No se extrapola esa excepción a consola.

## Comandos y verificación

```sh
python3 -m py_compile tools/replay_gc_trace_v3.py scripts/test_gc_replay_v3.py
python3 tools/replay_gc_trace_v3.py docs/reports/gc-trace-20261124/trace.bin --bank-fixture
# EXIT=2: discrepancia real del contador en GC_END, sin excepciones de parser.
python3 scripts/test_gc_replay_v3.py /home/icasula/e1-gc-replay-v3-20261124
# EXIT=0: 13 tests, con negativos/diagnósticos y contabilidad física.
clang++-19 -std=c++23 -O2 -I/home/icasula/e3-t5-f952-20261123/upstream/src tests/t8_gc_lru_stop_probe.cpp -o /home/icasula/e1-gc-replay-v3-20261124/lru-stop-probe
/home/icasula/e1-gc-replay-v3-20261124/lru-stop-probe
# EXIT=1: el header original invoca 585 callbacks pese a pedir parada.
```

También se ejecutaron los CLI del negativo (EXIT=2) y del control de contador
(EXIT=0). Comandos/estados exactos: cli-checks.json y probe-commands.json.
comparison.json resume inputs,
predicciones, resultados esperados y primera discrepancia; los replay completos
quedan en `/home/icasula/e1-gc-replay-v3-20261124/real-replay.json` y
negative-replay.json. Los controles binarios se versionan; no se altera trace.bin.
PROGRESS.md actualizado. No hay jobs activos, cambios productivos, NRO ni ME1
ejecutado; calibración final pendiente de consola.
