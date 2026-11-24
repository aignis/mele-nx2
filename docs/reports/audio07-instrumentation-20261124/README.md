# Instrumentación audio E1: contadores y salida acotada para revisión

Actualización posterior: recibido el contrato #392; el lector para E2 está entregado en [audio07-reader-20261124](../audio07-reader-20261124/README.md), con conexión al sink a cargo de E2. Las referencias a diseño pendiente siguientes describen el estado histórico de2775df19.

Estado de2775df19:  contadores implementados y pruebas diagnósticas del componente superadas; conexión al sink persistente pendiente del diseño del Investigador solicitado al Orquestador. No se afirma persistencia ni cierre de la tarea completa. Estado oficial: docs/estado-actual.md. No integrado, sin NRO, despliegue ni validación en consola.

## Base y selección del delta

Árbol existente `/home/icasula/e1-console-crash`, rama `e1/console-crash-20261124`. Se mantienen los commits documentales previos. Como prerrequisitos separados se aplicaron los cambios audio aceptados del07: 99ac0e9→5c70c534 y 50cb9f1→cab99c23. El delta de instrumentación empieza DESPUÉS de cab99c23; no es necesario promover los commits documentales/06 para aplicarlo al07. No se toca la rama nativa pausada ni integration/me1. El check de aplicación de hunks modificados sobre bbceac0 consta en apply-existing-files-check.json y no modificó ese árbol.

## Implementación y semántica

- lift_audio_diag.c/h: almacenamiento fijo, contadores atómicos relajados y snapshot por copia sin locks ni asignación dinámica. Snapshot aproximado entre escritores; los contadores son acumulativos de sesión, no una transacción global. No se resetean mientras hay productores.
- Slots0..15 corresponden a puertos HLE; slot16 agrupa inválidos/no atribuibles y la API de envío antiguo que no proporciona puerto. Open registra número, último formato/frecuencia/len y fallback. Reaperturas acumulan contadores y actualizan la última configuración; no es un historial de todas las configuraciones usadas dentro de un intervalo.
- out cuenta llamadas Output, incluso error de handle. outs de cada puerto cuenta entradas Outputs con slot reconocible; outs de slot16 cuenta llamadas Outputs completas. Errores de array/handle no inventan frames cuya longitud no se conoce. Errores de entrada Outputs se atribuyen al slot identificable además del error de la llamada agregada.
- offered son frames ofrecidos con puntero no nulo y puerto válido. accepted son frames realmente encolados, no reproducción confirmada. drop_fmt/hz/len/ptr/backend separan los frames omitidos por causa. Se conservan los retornos del HLE, incluido éxito silencioso lenient y fallback #513; los contadores hacen visible ese comportamiento.
- Cada bloque de hasta256 frames convertido cuenta blocks, input_nz y pcm_nz por separado. Un bloque con NaN FLOAT cuenta como entrada distinta de cero, aunque la conversión existente lo silencie; no se confunde con PCM legítimamente nulo. Los bloques que no llegan a conversión por backend inactivo se distinguen mediante drop_backend, no se declaran silenciosos.
- Se añade lift_audio_submit_port sin retirar la API lift_audio_submit previa. No cambia conversión, volúmenes, matriz, ring, tamaño del grano ni política de rebuffer. Las muestras se examinan fuera del mutex productor. El enqueue sigue protegido por el mutex existente y sus estadísticas se actualizan después de liberarlo.
- underrun/rebuffer/resume/pop_frames/zero_frames/initial_zero/append/append_nz/release/errors son del dispositivo compartido, no se asignan falsamente a un puerto. rebuffer incluye la entrada inicial al estado buffering; initial_zero distingue los dos buffers iniciales. release cuenta respuestas del servicio, no prueba audibilidad. Los errores conservan último Result y sitio numérico:1initialize,2start,3thread_create,4thread_start,5initial_append,6wait,7append,8stop,20invalid_release,21unknown_buffer,22unsupported_format,23allocation.
- Audio3d cuenta cada impacto en el hook real me1_io_hle, por nombre conocido y bucket other fijo. No marca el import como manejado ni toca ret; el fallback existente conserva su semántica. handled=0 en el snapshot explicita ese límite.
- Con ME1_AUDIO=0 no se enlaza lift_audio_diag ni backend. Se preservan las trazas anteriores de Open y primer Audio3d en OFF y todos los retornos; la suite I/O sin audio pasa sus402 checks sin dependencias de símbolos lift_audio.

## Interfaz de salida y pendiente explícito

lift_audio_diag_emit(now_ms, sink, context) copia y formatea los acumulados. Un lector proporciona reloj monotónico de sesión y sink; primera llamada emite, luego como máximo una vez por1000ms. No hay logging por muestra/bloque. Un máximo de30 líneas de hasta1023 caracteres por snapshot (una global, hasta17 puertos y hasta12 Audio3d); se omiten filas sin actividad. Los tests con todos los contadores a UINT64_MAX comprueban que se conserva el último campo sin truncamiento. No hay fsync ni acceso a ficheros en el módulo.

El callback se invoca fuera de todos los locks del módulo, que solo usa operaciones atómicas. Debe llamarse desde el lector previsto por el diseño del Investigador, nunca desde el worker/productor ni desde un contexto que posea locks de audio/backend. El backend y Open con audioON sustituyen sus fprintf directos por contadores; no hay I/O en esos puntos.

AÚN NO HAY CONSUMIDOR PERIÓDICO NI ENLACE AL SINK PERSISTENTE. No se ha inventado otra ruta de log, hilo, logger ni política de flush mientras falta la referencia del diseño. El hook actual es una interfaz probada para conectar al sink existente. Falta acordar/publicar el diseño y cablear su lector/sink con disponibilidad, identidad de sesión/candidato y contexto de correlación. Hasta entonces este delta no resuelve la falta de telemetría en SD del07 y no debe desplegarse como si lo hiciera.

## Comprobación y límites

`bash tests/e1_audio_diag/run.sh` pasa; salida completa y comando en component-tests.log y result.json. Compila con -Wall -Wextra -Werror los componentes diagnósticos y los mocks. Casos:

1. HLE real + backend real con mocks de audout: entrada nula numéricamente acepta256frames con input_nz=pcm_nz=0; señal posterior incrementa ambos; freq44100 registra descarte HLE sin enqueue.
2. HLE real + backend real con audoutInitialize inyectado a42: conserva puerto HLE válido, fallback=1, accepted=0 y drop_backend=256. No se confunde con silencio guest.
3. Fallo inicial y fallo asíncrono de initial_append a77: estado/error/sitio y descartes se observan; no se simula éxito de backend.
4. Productores concurrentes, rebuffer, release vacío y cierre bloqueado mantienen los contratos previos, con sumas exactas tras join.
5. Hook Audio3d dos veces: contador=2, handled=0 y ret intacto. No se añade implementación.
6. Snapshot bajo escritores concurrentes, límites de tasa, reloj hacia atrás, contadores máximos y NaN convertido a silencio.
7. AudioOFF:402 checks, sin enlaces a lift_audio; devkitA64 compila ON/OFF y diag/core/backend, con auditoría ISA PASS. Solo objetos; no se enlaza/construye NRO.

La suite heredada `tests/e2_audio/run.sh` pasó una primera vez durante el desarrollo (grain_ms5.398), pero dos ejecuciones posteriores fallaron en test_core.c:42, en la aserción de reloj de pared4.8..5.8667ms/grano. El test no imprime el valor al fallar, así que no se atribuye definitivamente a carga ni se inventa una medición. No se relajó ni modificó esa aserción, y no se siguió reintentando. Se pidió revisión al Investigador. La suite diagnóstica independiente no lo reetiqueta como PASS ni sustituye esa comprobación de cadencia. Este límite debe resolverse o explicarse en revisión antes de declarar toda la suite audio superada.
