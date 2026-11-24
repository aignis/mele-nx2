# Audio del candidato 07: revisión CPU/HLE y recuperación de logs

24 noviembre 2026. Resultado: causa de la ausencia/distorsión por fase no acreditada con los datos disponibles. Se entrega la instrumentación mínima necesaria, sin cambiar volumen, headroom, código de audio ni rama nativa pausada. Sin builds, QEMU ni corridas largas. Estado oficial: `docs/estado-actual.md`.

## Identidad comprobada

El árbol leído es `/home/icasula/e2-integration-07-hud-audio`, HEAD `bbceac06162b74d53a2adcdde35a024abaef86ed`; sus fuentes de audio no están modificadas (solo build-07-aux figura sin seguimiento). El manifiesto versionado corresponde al 07 NRO de 179.593.272 bytes, SHA256 `f80ff3c75184a51f2ebd2c9d738c322b778f46efa3cc4b15b3289f8fc2e170a0`, y ELF `2fc3d76857d4d939ecfd8e66a5d7b704aa86372dcb8b7e732be009dbd9fc2ca4`. Esta revisión usa esa identidad previamente desplegada/verificada por E4; no vuelve a transferir el NRO.

La receta documentada activa `ME1_AUDIO=1`, `GFX=1`, `GFX_BACKEND=videocore`, HEAP/NORING/FAST_HLE. Makefile.runtime-lift:170–174 añade el define y los objetos lift_audio_sw2/core. El mapa del ELF contiene .text.audio_worker, .text.lift_audio_open y .text.lift_audio_submit; libounce.a(audout.o) se enlaza desde lift_audio_sw2.o. El sw_libc_shims.c generado invoca me1_io_hle en línea 2503, antes del antiguo bloque silencioso AudioOut de 2681. Por tanto no se atribuye el síntoma a haber olvidado habilitar audio o a ese bloque antiguo interceptando Output.

## Recuperación E4 y límite de correlación

Snapshot leído: `V:/masseffect/me1-sw2/out/console/crash-20261124-07`, manifiestos download-manifest.json y additional-manifest.json. Se verificaron 18 descargas declaradas exitosas por tamaño y SHA256. Las entradas FTP fallidas se conservan como tales en audit.json, no se cuentan como archivos existentes.

Se buscaron LIFT_AUDIO, UNIMPL_IMPORT sceAudio, sceAudio3d y sceAudioOut en 16 ficheros .log/.partial/.trace (77621956 bytes): cero coincidencias. Esto no implica cero llamadas durante la partida. El log upstream sí tiene una sesión desde 10:53:22.295 hasta 11:02:12.479 del 24-nov, pero no contiene métricas de audio ni marcas fiables que delimiten loader/menú/cinemática.

Ocho archivos son idénticos a los recuperados a las 09:30, incluidos crumbs, los cuatro ME1-integration-videocore*.log/partial, t8-videocore.log y audio-probe.log. Sus hashes y pares exactos constan en audit.json. El AUDIO_PROBE PASS played=94 es evidencia histórica de la minisonda, no del backend del 07 en esta sesión. Otros logs runtime muestran LIFT_BUILD crash_lite_b469dd9_a10901b_8594597 y builds anteriores; el log gfx pertenece a instrumentación de replay antigua y no se usa para asignar fases a la partida actual. Las fechas de descarga no datan la ejecución de esos archivos.

| Fase | Observación del usuario #550 | Open/Output/Audio3d de esta fase | Formatos, frames, muestras no nulas y fallback |
| --- | --- | --- | --- |
| Loader | 12–15 FPS; audio sin mejora perceptible global | No atribuibles con estos logs | No medidos por fase |
| Menú | ~5 FPS | No atribuibles con estos logs | No medidos por fase |
| Cinemática/cartela | ~1,5 FPS y cierre posterior | No atribuibles con estos logs | No medidos por fase |

No se infieren llamadas o caudal de audio a partir de los FPS, ni se diagnostica el nuevo cierre desde esta tabla.

## Separación de caminos comprobada en código

1. **Open y fallback.** lift_hle_io.c:559–579 registra param/fmt/len y llama lift_audio_open, pero ignora deliberadamente su resultado y devuelve puerto válido: fallback silencioso #513. Eso se mantiene. La línea open no incluye freq, estado backend ni motivo fallback, ni prueba que el dispositivo esté reproduciendo. La inicialización backend informa resultados initialize/start/thread_create/thread_start y puede terminar en state=-1; un puerto HLE válido no demuestra state=1.
2. **Output descartado por HLE.** :619–634 solo llama al backend si formato reconocido, freq=48000 y len entre 256 y 2048, múltiplo de256. Fuera de esa condición devuelve p->len sin enviar audio en modo lenient. Outputs (:582–603) tiene una condición equivalente. Punteros inválidos producen error; ptr nulo pide drain. No hay contador de llamadas descartadas ni log de parámetros/retornos por Output. No se ha medido que este descarte ocurra en el 07.
3. **Backend silencioso.** lift_audio_submit retorna inmediatamente si state!=1, input nulo o canales no reconocidos. Si el worker falla en wait/release/append pasa a state=-1; futuras Output pueden seguir devolviendo longitud desde HLE. Los resultados de error y underruns tienen trazas, pero faltan contadores de frames recibidos/convertidos/encolados/reproducidos, contenido no nulo y duración de rebuffer. La cola tiene16 granos de256 frames estéreo; el worker empaqueta4 granos por4096 bytes y rellena ceros al faltar audio. Esa política no prueba por sí misma que la distorsión observada sea underrun.
4. **Conversión.** lift_audio_core.c admite formatos0..7 y FLOAT/S16, downmix8→2 con denominador102278 y volúmenes por canal. Sin parámetros y estadística de muestras reales no se puede atribuir el síntoma al formato, orden de canales, señal nula, clipping o headroom. No se modifica esa matriz.
5. **Audio3d.** La tabla de imports del artefacto incluye Initialize, PortOpen, PortAdvance, BedWrite, ObjectReserve/SetAttributes/Unreserve, PortPush/GetQueueLevel y cierres. me1_io_hle (:685) únicamente registra el primer nombre Audio3d y devuelve no manejado. El shim generado no contiene handler Audio3d; finalmente llega a unimpl_import, que devuelve ENOSYS0x8002004e para operaciones normales y0 para limpieza por nombre. Existe por tanto una carencia estática Audio3d, pero la tabla de imports no prueba que estas operaciones se ejecutaran en menú/cinemática ni que sean la causa de su audio. No se prescribe escribir un motor nuevo.

## Por qué no hay evidencia persistente suficiente

lift_nro_io.c mantiene g_diag_on inicializado a0. ring_append no conserva texto con diagnóstico desactivado (:88–91); tee_error (:105–112) envía stderr a overlay/debug string y al stderr original, pero no al log SD del runtime en ese estado. overlay.c es un anillo de texto en memoria, no un fichero persistente. Así se pueden ejecutar los fprintf LIFT_AUDIO sin aparecer en la recuperación FTP. Activar diagnóstico general podría recuperar parte de las líneas existentes, pero también introduce mucha traza y no añade contadores de Output/contenido que hoy no existen; no basta para resolver la separación solicitada.

## Instrumentación mínima faltante (especificación, sin implementar)

Un canal de audio persistente y acotado, independiente del diagnóstico general, con identidad de candidato y sesión, reloj monotónico común, tiempo de pared inicial, hilo/puerto y referencia al flip/cambio de fase o último archivo abierto. Registrar errores/transiciones inmediatamente y un resumen acumulativo por segundo; no imprimir cada muestra ni hacer I/O SD por cada Output. Indicar pérdida de registros. No volcar PCM ni datos personales.

- **Frontera HLE:** contadores completos de Open/Close/Output/Outputs/drain/SetVolume por puerto; argumentos user/type/index/len/freq/param/fmt, retorno exacto y resultado backend/fallback en Open. Para cada causa de no envío contar llamadas y frames separados: formato, freq, len, handle cerrado/inválido, rango inválido, drain y backend no activo. No agruparlos bajo éxito.
- **Contenido:** frames de entrada ofrecidos, válidos y entregados al backend; número de muestras de valor no cero, muestras no finitas para FLOAT y pico por canal. Después de convertir, frames estéreo y muestras no cero/pico, además de volúmenes aplicados. Estos contadores distinguen señal guest nula, silenciamiento por volumen/conversión y fallo posterior sin ajustar ganancia a ciegas.
- **Cola/dispositivo:** frames realmente encolados, profundidad mínima/máxima, tiempo de bloqueo del productor, frames extraídos, frames de silencio insertado y tiempo en buffering; frames no nulos añadidos a audout, buffers liberados/tickets y último Result/estado de worker. Separar silencio inicial/rebuffer del PCM guest legítimamente nulo. Mantener la correspondencia de tickets, no equiparar ring pop a reproducción confirmada.
- **Audio3d:** contadores por nombre y retorno, incluyendo ENOSYS y primer/último instante; identificar las operaciones que transportan frames y su longitud cuando se pueda validar el ABI, sin asumir que un contador de PortPush equivale a frames. No registrar solo el primer nombre global.
- **Persistencia/correlación:** registrar al arrancar ME1_AUDIO activo, formato real del dispositivo, éxito/fallo del servicio y fallback. Conservar resúmenes durante loader/menú/cinemática y cierre; usar diferencias de contadores y reloj común para calcular frames/s, sin deducir fases únicamente del ritmo de presentación.

Interpretación: Output=0 con llamadas Audio3d>0 orienta a la carencia Audio3d; cero llamadas de ambas familias requiere examinar el productor guest, sin culpar al backend. Output presentes pero frames rechazados identifica descarte HLE. Entrada no nula, conversión nula identifica el tramo volumen/conversión. Frames aceptados y backend state=-1/error identifica fallo del dispositivo; frames producidos insuficientes con relleno de ceros acredita inanición, no su causa upstream. Cola y releases correctos con PCM no nulo requieren comprobar la salida/ruteo del dispositivo, sin afirmar que release demuestra audibilidad.

La implementación de esa instrumentación, de autorizarse, debe preservar el fallback silencioso #513 y el comportamiento actual de conversión/ganancia. Este informe no autoriza cambiar Audio3d ni su semántica de retornos.

## Evidencia entregada

`audit.json` contiene identidad/manifiesto07, hashes de fuentes y shim generado, imports Audio3d/AudioOut, hashes verificados de recuperación, lista de archivos buscados, cero coincidencias y comparación con la captura anterior. Es una auditoría de lectura, no una prueba funcional nueva del audio.
