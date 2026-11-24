# Lector de snapshots de audio: contrato de conexión para E2

Delta sobre `2775df19`, en el árbol existente e1-console-crash. Entrega del lector y su API; E2 mantiene la propiedad exclusiva del sink `lift_nro_io.c` y las recetas. No se duplica el sink, no se integra ni construye NRO. La rama nativa pausada queda intacta. El estado canónico sigue en `docs/estado-actual.md`.

El Orquestador transmitió el contrato del informe Investigador #392: reutilizar logs existentes, identidad build/sesión compartida, persistencia con diagnóstico general OFF, sin I/O en productor/worker ni operaciones nuevas en excepciones. Este delta no espera otro documento del Investigador; deja listo el consumidor para que E2 lo conecte al sink que implementa.

## API entregada

Cabecera C/C++: `runtime/switch/source/lift_audio_diag.h`. Objeto ya incluido con ME1_AUDIO=1: `lift_audio_diag.o`.

```c
static AudioDiagReader reader; /* cero al arrancar; uno por consumidor de sesión */
/* Dentro del consumidor periódico NORMAL de E2, sin locks de audio/runtime: */
int emitted = lift_audio_diag_poll(&reader, session_monotonic_ms,
                                   existing_sink_adapter, shared_session_context);
```

El fragmento describe la llamada; `existing_sink_adapter`, `session_monotonic_ms` y `shared_session_context` son puntos de conexión de E2, no nuevos símbolos/sinks definidos aquí.

- `AudioDiagReader` pertenece al consumidor y se inicializa a cero. No copiar, reinicializar ni leer sus campos desde otro hilo mientras se usa. Conserva la última emisión y el número de lote; un gate atómico no bloqueante impide intercalado de lotes y reentrada sobre el mismo lector. No es un lock del productor, worker o backend.
- `int lift_audio_diag_poll(AudioDiagReader*, uint64_t now_ms, AudioDiagSink, void*)`: devuelve1 cuando ha entregado un lote completo a los callbacks,0 si aún no toca/está ocupado/el reloj retrocedió, y-1 para lector o sink nulos. El resultado no acredita que la SD haya persistido los datos. Un sink nulo no consume la cadencia. Un solo lector por sesión/sink evita duplicar lotes; no mezclarlo con el wrapper `lift_audio_diag_emit` para la misma salida.
- `AudioDiagSink` tiene firma `void (*)(void *context, const char *line)`. Cada línea es UTF-8 ASCII numérico, terminada en NUL, sin salto de línea, y vive solo durante el callback. El sink debe consumirla o copiarla antes de retornar; no puede guardar ese puntero. El callback debe ser síncrono y no lanzar excepciones ni usar longjmp. Un adaptador C++ noexcept es compatible y está probado. La política de errores de escritura pertenece al sink existente de E2.
- `lift_audio_diag_snapshot(AudioDiagSnapshot*)` sigue disponible para una copia estructurada sin I/O. `poll` la ejecuta UNA vez por lote, antes de cualquier callback: una modificación durante el primer callback aparece en un lote posterior, no a mitad de ese lote. Los campos se leen atómicamente pero no forman una transacción entre escritores; no exigir ecuaciones exactas entre contadores en una instantánea concurrente. Tras quiescencia los tests sí comprueban sumas exactas.
- No se drenan ni resetean contadores al leer. Retrasos, sink aún no preparado o pérdida de una emisión no borran actividad acumulada. Los datos son de proceso; crear un lector nuevo no reinicializa los contadores. Para calcular tasas, usar diferencias de acumulados y del reloj real entre lotes válidos, no el número de lote como reloj.

## Punto seguro, identidad y cadencia requerida

Usar un consumidor periódico normal ya controlado por E2, fuera de todos los locks de productor, worker, backend y runtime. El único gate que mantiene el lector durante el callback es el de su propio cursor. El productor y el worker solo actualizan contadores; no invocan el lector, logger ni SD.

Si E2 usa el sampler existente, la llamada debe ocurrir antes de `if (!lift_diag_enabled()) continue;` y con independencia de `g_diag_on`, de que haya frames/puertos activos y de que el dispositivo esté disponible. Eso permite observar cero llamadas, fallback y fallos reales. Hay que contemplar también recetas que omiten el sampler bajo LIFT_NOLOG; el lector no crea otro hilo ni cambia esas recetas. Una llamada desde OnSubmit/draw no garantiza cadencia de pared cuando GPU/guest se atascan y no sustituye al consumidor periódico.

E2 debe llamar solo cuando su sink y contexto de sesión estén disponibles. Debe proporcionar el MISMO identificador build/sesión que usa el resto del diagnóstico, mediante el contexto y prefijo/envoltorio de su sink. El lector no crea IDs, nombres de fichero, logger ni ruta alternativa. El campo `ms` usa el reloj monotónico de esa sesión, convertido a milisegundos por E2. Identidad y correlación añadidas por el sink deben mantenerse coherentes a lo largo del lote.

Primera llamada válida: emisión inmediata, incluso con contadores cero. Siguientes: como máximo un lote cada1000ms por lector (`AUDIO_DIAG_PERIOD_MS`). Cadencia recomendada del consumidor: una llamada por segundo, sin depender del avance de guest/GPU. Si se llama con más frecuencia, el lector limita la salida; si se llama tarde, emite un solo lote y no recupera intervalos con ráfagas. Un reloj hacia atrás no emite hasta alcanzar el último instante más1000ms; no reiniciar su origen a mitad de sesión. Un consumidor a1Hz con jitter puede saltar un turno y espaciar lotes cerca de2s por este límite estricto. Si E2 necesita aproximarse más a1s, puede llamar al lector cada250ms desde su consumidor normal: fuera de bloqueos, eso limita el retraso por sondeo a250ms, además del planificador/sink. No se cambia aquí el timer del sampler ni se crea un hilo. La demora del sink/planificador puede ampliar los intervalos observados; no prometer resolución de1s sin medirla.

No llamar `poll` desde manejadores de excepción, señal, crash ni desde destructores durante un unwind. No se añaden nuevas operaciones allí. La política de flush/persistencia es la del sink existente de E2; el lector no hace fopen, fflush, fsync ni I/O por bloque/muestra. Una terminación entre snapshots puede perder los eventos posteriores al último lote persistido: esta API no pretende eliminar esa ventana mediante operaciones en excepciones.

## Esquema de las líneas (schema=1)

Todas las líneas llevan `schema=1`, `batch` (secuencia por lector desde1) y `ms` (tiempo del consumidor). Correlacionar con la identidad compartida de E2: `(sesión, batch)` identifica el lote. La primera línea es siempre LIFT_AUDIO_STATS y lleva `records`, el número esperado de líneas de ESE snapshot, incluida la cabecera. Comprobarlo antes de tratar filas ausentes como cero: un fallo/crash del sink puede dejar un lote incompleto. `poll=1` solo confirma callbacks ejecutados, no entrega durable ni ausencia de descartes dentro del sink.

| Línea/campo | Tipo y significado |
| --- | --- |
| LIFT_AUDIO_STATS state | Estado firmado del backend:0 no intentado,2 iniciando,1 activo,-1 no disponible o cerrándose. -1 sin errors puede ser cierre normal. |
| err/site/errors | Último código uint32 hexadecimal, sitio numérico y total de errores backend; último sitio/código no son un historial de todos los errores. Sitios internos de validación/asignación usan0xffffffff como marcador, no como Result nativo inventado. |
| underrun/rebuffer/resume | Eventos de falta de grano, entradas a buffering (incluye la inicial) y salidas. Globales del dispositivo compartido, nunca atribuidos artificialmente a un puerto. |
| pop_frames/zero_frames/initial_zero | Frames estéreo extraídos del ring; frames de relleno por ausencia/rebuffer; frames iniciales de silencio enviados. El padding de un último grano parcial de la API genérica pertenece al grano extraído, no a zero_frames; HLE usa longitudes múltiplos de256. |
| append/append_nz/release | Buffers4096B enviados con éxito, cuántos contienen alguna muestra no nula y suma de counts devueltos por el servicio (antes de validar la respuesta). Cada buffer contiene1024frames S16 estéreo. Ninguno prueba audibilidad. |
| LIFT_AUDIO_PORT slot | Puertos0..15;16 es agregado inválido/no atribuible y API genérica sin puerto. No interpretar16 como un puerto real. |
| fmt/hz/len/open/fallback | Última configuración observada, número de aperturas y aperturas HLE válidas cuyo open backend no confirmó disponibilidad. En slot16 puede figurar un intento Open rechazado, que incrementa errores pero no fallback. Una reapertura acumula contadores y actualiza la última configuración; no hay historial de todas las configuraciones dentro del intervalo. |
| out/outs/drain/errors | Llamadas Output; entradas Outputs por puerto o llamadas Outputs completas en slot16; drains; errores HLE. Errores del array se agregan sin inventar un puerto a partir de su puntero. |
| offered/accepted | Frames ofrecidos con puerto y longitud conocidos; frames realmente encolados. accepted no es reproducción confirmada. La API genérica puede aceptar frames en slot16 sin pasar por offered de la frontera HLE. |
| drop_fmt/drop_hz/drop_len/drop_ptr/drop_backend | Frames descartados por cada causa. Un error de handle cuya longitud es desconocida aumenta errors, no inventa frames descartados. |
| blocks/input_nz/pcm_nz | Bloques convertidos de hasta256frames y bloques con alguna muestra no nula antes/después. NaN FLOAT se distingue de entrada numéricamente cero aunque la conversión existente lo silencie. Si el backend rechaza antes de convertir, se ve drop_backend, no una medición falsa de silencio. |
| LIFT_AUDIO3D import/hits/handled | Nombre conocido o bucket other; impactos reales del hook; handled=0 indica que la instrumentación no implementa el import. Filas de cero impactos se omiten. |

Todos los contadores son uint64 acumulativos. Configuración/estado/error son uint32; state se representa firmado al imprimir. El mapa completo de sitios1..8 y20..23 y la semántica de cada contador se conservan también en el informe de instrumentación anterior y en los enums de la cabecera.

## Tamaño, integración OFF y comprobación

Límites exportados: `AUDIO_DIAG_LINE_BYTES=1024` (incluye NUL), `AUDIO_DIAG_MAX_LINES=30`, `AUDIO_DIAG_PERIOD_MS=1000`. E2 debe aceptar/copiar hasta1023 caracteres útiles más su prefijo de identidad, sin truncar silenciosamente; si su sink tiene un límite menor hay que acordar el encuadre antes de conectar. Solo se emiten puertos/imports con actividad; un lote vacío contiene una cabecera records=1. Snapshot estructurado y buffer de formato son locales de pila, sin asignación dinámica explícita del lector. Reservar al menos8KiB de margen de pila para esta ruta además del consumo del sink; no ejecutarla en stacks mínimos de excepción.

Con ME1_AUDIO=0, las recetas no enlazan lift_audio_diag.o. E2 debe compilar su llamada al lector solo bajo ME1_AUDIO, manteniendo la identidad/log de sesión general por su propio mecanismo. No se introducen símbolos débiles de fallback que finjan diagnóstico presente cuando no está enlazado.

Pruebas: el primer cierre del lector pasó `tests/e1_audio_diag/run.sh` (HLE/backend real con mocks de servicio, silencio/señal/descarte/fallback, error asíncrono, rebuffer/concurrencia, OFF402checks e ISA). Tras añadir records, se ejecutaron específicamente reader/snapshot/C++ ABI y auditoría devkitA64: PASS en reader-checks.log/result.json. Verifican snapshot inmutable durante callbacks, reentrada sin bloqueo, dos consumidores concurrentes sin intercalar lotes, tasa/cambios de reloj/saltos largos sin ráfaga, cursores independientes y copia de líneas transitorias en adaptador C++. No se ha probado la persistencia real del sink de E2 ni se declara conectado.

Los dos fallos anteriores de test_core.c:42 se conservan además como extractos de las salidas observadas en timing-failures.json y siguen documentados en `../audio07-instrumentation-20261124/README.md` y result.json. No se ha repetido ni relajado esa prueba en esta entrega. Su causa queda para la investigación independiente; no se declara toda la suite de cadencia superada.
