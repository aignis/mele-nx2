# Meseta del conjunto: primer corte sin consola

El run `ME1-COMBINED-a869cb44d9001109` termina con 239 muestras iguales
en HLE=75499317, switches=3539124 y SubmitFlip=1731. El heartbeat seguía
escribiendo. No hay evidencia suficiente para decidir si el hilo runtime estaba
ejecutando código guest, ejecutando código host o esperando en una llamada host.
El cierre manual comunicado no explica la meseta que lo precede.

Evidencia original, intacta: `out/console/combined-final-read-20261123-100016`.
Análisis de este corte: `out/combined-stall-observability-20261123-101622`.
Estas rutas parten de la raíz del proyecto, fuera del worktree y de Git.

## Hallazgo que reduce la hipótesis GPU

`lift_render_job.c` llama al sink y **después de que retorna** llama a
`lift_guest_timing_end`. Este último almacena la muestra que se imprime como
`LIFT_PERF GUEST_FLIP`. El log final contiene esa muestra para flip1731, con
`sink_ns=450100544`. Por tanto, el sink de ese flip ya había retornado.
No es solamente una inferencia desde `worker_end`.

Ambos archivos coinciden, normalizando únicamente CRLF, con las fuentes selladas
del candidato original. Además, `me1_replay.o` histórico conserva SHA256
`33371409bd1577e607e0a65c36c2fb4c88192a90a4a2c158e1a4e68d2086410a`.
Su desensamblado confirma las llamadas semaphoreSignal/semaphoreWait del sink y
las del worker persistente; los extractos se conservan fuera de Git.

La última crumb es posterior al SubmitFlip del log y contiene hle=75498930;
el heartbeat llega después a 75499317. No prueba el PC final, pero acredita
actividad instrumentada posterior a la presentación observada. No se sostiene
una espera terminal **dentro del sink de flip1731**. Esto no equivale a que todo
el dispositivo estuviera idle, ni excluye una espera posterior ajena a ese sink.
No hay flip1732 observado ni otro `worker_begin` posterior en los registros.

## Qué falta y qué muestran los diagnósticos actuales

| Punto | Evidencia existente | Hueco durante la meseta |
|---|---|---|
| UI | COMBINED_PROGRESS aproximadamente cada segundo | No tiene timestamp por muestra ni ticks CPU del hilo runtime |
| Dispatch | HLE cuenta entradas antes de despachar; last_shim; crumb decimada | No hay pareja persistente entry/exit por fibra; última crumb no identifica llamada activa |
| Guest | g_blocks y g_last_block atómicos por slot en lift_diag_block | No se vuelcan desde UI con LIFT_NOLOG; solo cubren cruces indirectos, no un bucle de ramas directas |
| Scheduler | g_current_idx, estados FREE/RUNNABLE/RUNNING/DONE, profundidad HLE | Son propiedad del hilo runtime, sin snapshot concurrente seguro. No leerlos desde UI ni confundir RUNNABLE con progreso |
| Worker | worker_begin/acquire_begin/acquire_end/worker_end y tiempos | El volcado llega al cierre; no muestra estado de OS actual ni todos los bordes Vulkan |
| Vulkan | queueWaitIdle, fence wait de presentación de 1s, acquire de timeout infinito, present | Sin bordes begin/end persistentes para cada espera. El timeout de fence no permite suponer que todas las otras esperas tengan timeout |
| Vídeo | MOVIE_ROUTE y aperturas de archivos | Ruta del renderer no es clip/frame/PTS/EOF. No hay telemetría del decodificador guest ni correspondencia temporal con el vídeo observado |

El sampler de `lift_nro_io.c` ya dispone de muestreo de bloques por slot, pero
`lift_sampler_start` retorna sin crearlo bajo `LIFT_NOLOG`. Activarlo entero
añadiría un hilo, trazas y flushes: no es el corte mínimo.

`lift_trace`/`lift_trace_hle` tampoco reparan este hueco al conservar NORING=1 y
LIFT_NOLOG. HOST_WAIT_TRACE y HOST_SYNC_HLE se imprimen tras retornar la llamada,
con decimación; no identifican una llamada que no vuelve.

Las esperas cooperativas en `me1_sema_wait`, `wait_equeue`, MutexLock/CondWait
de libc_shims y join normalmente llaman a `me1_yield`. Si se alternaran fibras,
switches crecería. Puede no haber otra RUNNABLE, el hilo puede estar en una
espera host, o un bucle puede evitar los puntos de cuota. El código desactiva
la cuota mientras hay profundidad HLE; no se cambia esa política aquí.

## Hipótesis y predicciones comprobables

1. Bucle guest sin nuevos HLE ni yields: ticks CPU runtime crecientes. Los bloques
   indirectos podrían crecer; si el bucle es directo, pueden permanecer iguales.
   Esto no prueba deadlock frente a trabajo largo útil, incluida decodificación.
2. Espera host del runtime (IO, sincronización o una llamada GPU posterior): ticks
   CPU runtime casi inmóviles, HLE/switches/bloques inmóviles. La última marca del
   worker permite distinguir trabajo pendiente observado de un worker que terminó;
   no identifica por sí sola la llamada host bloqueada.
3. Espera en worker gráfico: último worker_begin/acquire_begin sin fin de la misma
   tarea, junto con runtime sin CPU. Requiere correlación por flip y observación
   temporal, y sigue siendo candidato a espera gráfica, no prueba de fallo GPU.
   El sink1731 retornado en el run original contradice esta variante para ese job.
4. Reproducción visible o repetida mientras el guest sigue: vídeo externo con
   tiempos y crecimiento de contadores. Una imagen inmóvil no distingue un clip
   detenido, una pantalla anterior conservada ni un frame mal presentado. Si
   los contadores no crecen, falta PC/estado del decodificador para separar
   trabajo guest largo de bucle improductivo.

Job1492 falló sin draw reconocido y hubo avance posterior. No se emplea como
explicación de la meseta. Los misses1508/1619 tampoco la explican por sí solos.

## Instrumentación mínima preparada y desactivada

`LIFT_STALL_OBSERVER`, además de LIFT_COMBINED_REVIEW y LIFT_GFX, activa un
observador en el heartbeat UI existente. No se añade hilo, hook de dispatch,
callback, yield, espera, consulta Vulkan ni lectura del guest. El pipeline de
construcción no habilita esta opción; no se ha generado NRO nuevo.

Se registra una muestra inicial y luego, al detectar tres heartbeats iguales,
una cada diez heartbeats de meseta. Es cadencia por muestras, no un reloj.

- STALL_SAMPLE incluye build, secuencia, ticks begin/end y frecuencia real del
  contador, handle runtime, resultado de svcGetInfo y ticks CPU acumulados.
- STALL_SLOT copia solo g_blocks/g_last_block ya atómicos de slots usados.
  `last_indirect` significa última entrada indirecta observada, nunca PC actual.
- La última WorkerMark se copia con un único intento de adquirir el lock
  existente; si está ocupado se indica worker_busy y worker_valid=0, sin esperar.
  No se usan los ceros del registro inválido como worker terminado.
- STALL_END delimita el grupo y registra resultado de escrituras previas.
  Su propia ausencia implica captura incompleta; el sink no es transaccional.

Un cpu_rc distinto de cero significa dato desconocido, no CPU=0. La lectura de
ticks de otro hilo aún no se ha validado en Horizon. Los campos se muestrean
secuencialmente, sin snapshot global atómico. El observador no inspecciona los
estados privados del scheduler ni publica un supuesto HLE activo.

Con la opción ausente no cambia el código de las dos unidades compiladas:
compilación ARM64 de control antes/después conserva idénticas las secciones
asignables extraídas con objcopy. Esto no acredita todo el enlace histórico.
Con la opción activa hay coste de consultas/formato/IO SD y posible contención
del sink de diagnóstico, aun tomando el lock de muestras sin espera. No se
promete rendimiento idéntico ni se considera una prueba de fps. No cambian
prioridades, cuotas, timeouts, semántica de sincronización ni rutas de render.

## Prueba discriminante concreta, pendiente de revisión

Antes de construir un candidato: revisar este diff y verificar el observador
con los controles locales. Si se acepta, candidato con ID nuevo, manifiesto y
link_guard completos, runtime/corpus compatibles y paquete renderer fijado;
no reutilizar el ID original ni transferir automáticamente. No usar la copia
histórica del constructor como si activase por sí sola la nueva opción.

Una ejecución, mismo takeover/recursos/cuota1000, diagnósticos activos sin toggle.
Preservar los logs SD antes del arranque, registrar vídeo con tiempos de
Press any button → Start New Career → vídeo/inmovilidad. Recuperar dos partial
durante la meseta separadas por al menos 15s, antes de salir manualmente;
deben incluir dos grupos STALL completos con CPU válido.

Comparar ΔticksCPU, Δbloques por slot, last_indirect, último worker y su edad
en el mismo dominio de reloj. No mezclar CLOCK_MONOTONIC de GUEST_FLIP con
armTicksToNs de WorkerMark sin calibración. El grupo STALL lleva tick_hz para
sus tiempos; el header __SWITCH2__ y las conversiones deben quedar fijados en
la construcción revisada.

Resultado CPU creciente clasifica «runtime ejecutando»; CPU inmóvil y worker
pendiente clasifica «espera gráfica candidata»; CPU inmóvil y worker terminado
clasifica «runtime sin CPU, sin job activo observado». Ninguno prueba por sí
solo causalidad. Vídeo más contadores distingue actividad visual repetida de
meseta instrumentada. Un grupo incompleto, CPU inválida o lock ocupado deja la
pregunta abierta; no se convierte en PASS.

Si queda ambiguo, siguiente corte separado: entry/exit HLE por fibra con token
de anidación y sitio/argumentos, publicación atómica del estado del scheduler
por su propietario, y bordes de esperas host/Vulkan con identidad de job y
timestamps. No leer estructuras no atómicas con seqlock improvisado ni pausar
el hilo para obtener PC en esta prueba: altera lo observado. Asociar después
clip/frame/PTS con símbolos y estado reales del decodificador del juego;
no inventar un hook Bink desde MOVIE_ROUTE. Ese corte no está implementado.

## Validación local

`runtime/switch/test/test_stall_observer.py --out NUEVO` extrae la función real
y la ejecuta con servicios falsos bajo compilador host o ARM64/QEMU: baseline,
cadencia, progreso que rompe meseta, lock ocupado sin espera, IO fallida,
CPU inválida y handle ausente (cinco escenarios). No es prueba del kernel SD
ni de concurrencia completa del juego. El primer intento no encontró cc;
v2 usa el compilador ARM64/QEMU ya instalado, sin instalar herramientas.

`verify_compile.py` en el directorio de evidencia compila las dos unidades para
ARM64 con la opción activa e inactiva y compara las secciones asignables del
control desactivado contra HEAD previo. No enlaza ni produce NRO. El
desensamblado histórico, hashes y fuente temporal de la comparación permanecen
fuera de Git. Sin nueva prueba de consola ni FTP en este corte.
