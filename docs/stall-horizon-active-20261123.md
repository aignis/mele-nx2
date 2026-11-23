# Meseta Horizon ME1-STALL: evidencia recuperada en vivo

23-nov-2026. Build ME1-STALL-959b44bcf4c5905b. El usuario confirma video colgado. Recuperacion FTP exclusivamente de lectura (LIST/RETR), sin mover NRO, informes ni recursos activos. Se aviso que las dos ventanas bastaban para cerrar; no se infiere cierre completo de ese aviso.

## Identidad e integridad

Directorio local desde raiz del proyecto: `out/console/stall-active-read-20261123-105905`.
NRO atribuido por ID en logs y transferencia E2 verificada en `out/console/e2-stall-transfer-preflight/transfer.json`: SHA256 72fcd3e7b4b969dbacd637f37c534ffdf368e4df497f4e27e79b539d4090903c. No se relee ni modifica el NRO durante este corte.

- first.partial: 367895 bytes; lectura 09:59:06.224290 a 09:59:06.295381 UTC; SHA256 640ee7752871e50222e4aed1e56f5b9a9e2946a9d25ad4e3eedfad6ed67d71b1.
- second.partial: 387915 bytes; lectura 09:59:49.504414 a 09:59:49.575121 UTC; SHA256 a7270b1c7c343842e8f9ad9c238d99cc27cd3ffcbbbcaebc73bc86368999d705.

Hora local Europe/Madrid = UTC+1. Son lecturas binarias crudas distintas de un archivo append; first es prefijo exacto de second y second de supplement. Un solo COMBINED_BOOT/contexto, build unico y contadores monotonos. Etiqueta externa `stall-active-read-20261123-105905`, no un ID de run emitido por el kernel. Cero NUL y LF final; no se editaron las capturas ni se extrajeron falsos runs.

## Comparadores y limite detectado

check_combined_game_log.py da CPU_PROGRESS_ONLY sobre ambas capturas (448/491 muestras) y suplemento (545), nunca PASS visual. El comparador de parejas original devuelve STALL_PAIR_UNKNOWN, salida1: progress changed adjacent to group. Causa concreta: baseline STALL seq1 en linea73; progreso previo linea72 hle0/switches0/flip0 y siguiente linea85 hle1259370/switches242064/flip0. El comparador exige meseta tambien en grupos historicos anteriores a los seleccionados. Ese baseline de arranque no es una meseta y no invalida por si solo los grupos posteriores. No se modifica el comparador ni se reclasifica su resultado como PASS.

Analisis suplementario reproducible: `analyze-selected.py` y `selected-analysis.json` en el directorio de evidencia. Selecciona grupos completos en archivos originales y conserva offsets; comprueba arranque unico/prefijo, identidad, secuencia, SLOT sin duplicados/rango valido/suma exacta, STALL_END io_ok1, progreso anterior y posterior y progreso invariable en toda la ventana elegida. No ignora campos desconocidos de los grupos seleccionados. Resultado del analisis acotado: SELECTED_WINDOW_COMPLETE. Siguiente arreglo del comparador, separado: validar estructura de grupos historicos sin exigirles meseta; exigir meseta a la ventana seleccionada y controles de baseline movil.

## Ventana observada

| Campo | Grupo8 en first | Grupo13 en second |
|---|---|---|
| Lineas progreso previo / SAMPLE / END / progreso siguiente | 13927 / 13928 / 13957 / 13958 | 14127 / 14128 / 14157 / 14158 |
| tick_begin | 8208567472146 | 8210138806537 |
| tick_end | 8208567472173 | 8210138806570 |
| STALL_END tick | 8208572314373 | 8210144372897 |
| tick_hz | 31250000 | 31250000 |
| runtime_handle | 0x2e101d8 | 0x2e101d8 |
| cpu_rc | 0x0 | 0x0 |
| cpu_ticks | 5410980182 | 6981606200 |
| blocks | 144252857 | 144252857 |
| worker_valid / busy | 1 / 0 | 1 / 0 |
| worker_seq / flip / mark | 7044 / 1762 / 3 (END) | 7044 / 1762 / 3 (END) |
| worker_wall_ns / result | 262610714993216 / 0 | 262610714993216 / 0 |

Separacion conservadora entre END8 e inicio13: 50.127749248 s, superior a15 s. Entre inicios:50.282700512 s. Progreso adyacente identico: HLE75516237, switches3510734, SubmitFlip1762. No hay incremento de estos tres contadores entre los grupos. Delta CPU=1570626018 ticks; delta bloques0. Los 28 slots emitidos conservan tanto blocks como last_indirect; no aparecen ni desaparecen slots.

Slots presentes: -1,0..15,17..27; el16 y los no emitidos tienen cero bloques en ambos snapshots segun cobertura y suma del observador. Slot-1:141150434 bloques y last_indirect0x163fcc0. Slot15:1320337 y0x15a0e00. Slot19:1358649 y0x164a2e0. Todos los valores por slot quedan en selected-analysis.json; no son PCs actuales. La ausencia de un slot emitido no demuestra ausencia de una fibra o hilo.

cpu_rc0 significa consulta aceptada sobre handle estable, no validacion independiente completa de semantica del kernel. Condicionando a que ThreadTickCount comparta las unidades del contador fisico, deltaCPU equivale a50.260032576 s y ratio CPU/pared0.999549: consistente con runtime ejecutando casi un nucleo, sin usarlo como benchmark. La conclusion directa es incremento de CPU contabilizada, no una instruccion determinada ni trabajo util.

WorkerMark permanece END1762 con resultado0, no ocupado ni invalido en estos grupos. Su edad al inicio13 es113.726815968 s usando exclusivamente CNTPCT y la conversion Switch2 fijada de32ns/tick. No se mezcla con CLOCK_MONOTONIC de GUEST_FLIP. Una marca END no es estado OS ni prueba de GPU idle; invalidez/busy habrian dejado el dato desconocido.

## Suplemento y contexto

`switch.log` recuperado:45850986 bytes; raiz `.log`:10 bytes. supplement.partial es prefijo extendido con grupos hasta18 y volcado de rendimiento. WORK_TOTAL jobs1762/failed1/last_flip1762; worker_end1762 con cpu_rc0/result0. GUEST_FLIP1762 registra retorno del sink (sink_ns462862976). El fallo anterior job1545 ocurre sin draw reconocido y hay avance despues: no explica por si solo la meseta terminal.

Ultima crumb de log n14670: bloques144250000, HLE75513600, last0x164a2e0, shim pthread_mutex_lock, slot15. Es anterior a la meseta, no HLE activo ni PC detenido. El ultimo texto GFX_DIAG disabled aparece en el log recuperado; los grupos seleccionados ya estaban completos en las dos lecturas anteriores. No atribuir causalidad a ese cambio ni afirmar continuidad de todas las trazas graficas. No hay LIFT_EXIT ni ENTRY_DONE en supplement.partial: el volcado de rendimiento no sustituye evidencia de cierre completo.

shaders.me1spk y shader-mode.txt recuperados coinciden por SHA con la entrega sellada. pipelines.vkcache:1545260 bytes, SHA256 66a31f6d1a07fc537488a46237de0fdac1329dbddb9fccce29b2a9a22b06c065, sin equivalente sellado. El dump completo y cache global OunceVK no se hashean ni sellan en este corte. No atribuir diferencias respecto al run anterior (flip1731 frente a1762, etc.) solo al observador. Los recursos recuperados y todas las capturas quedan locales, fuera de Git.

## Diagnostico y siguiente corte

Runtime contabiliza CPU mientras no avanza en HLE, switches ni bloques indirectos. Esto debilita una espera completamente dormida del runtime o una espera terminal sin CPU en el worker del ultimo flip; es compatible con bucle de ramas directas guest, trabajo host o una espera activa. No distingue estas posibilidades ni identifica clip, frame, PTS, lock o funcion causal. No equivale a deadlock demostrado, equivalencia CPU completa, imagen correcta o menu completo.

El siguiente corte debe publicar entry/exit HLE por fibra con anidacion y sitio desde su propietario y, si hace falta, muestreo de PC seguro con contrato de plataforma. No leer estados privados del scheduler desde UI ni asumir que la ultima crumb sigue activa. Mantener cuotas/esperas/renderer y separar cambios de recursos globales. La ruta grafica sigue siendo replay local historico; este ensayo no valida la PoC f952 aplicada al juego.

Documentacion propia solamente; sin cambios de runtime, comparadores, binarios o configuracion. Scripts, bytes crudos, salidas de comparadores y hashes completos en el directorio de evidencia; manifiesto local sella todo salvo el propio manifiesto.
