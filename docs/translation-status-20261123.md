# Traducciones y ejecucion: corte revisado del 23-nov-2026

Actualizacion documental sobre caaefc3853e74d13b527cee87c74f16885dfb788.
Conserva sus inventarios historicos y distingue compilacion, bancos y ejecucion del juego.
Las ramas y pruebas citadas no se presentan como integradas en master. F22 no se reetiqueta con resultados de candidatos posteriores.
Los informes de consola permanecen locales: las rutas de abajo permiten localizar originales sin publicar datos ni binarios del juego.
Decisiones del equipo aplicadas: #357, #361, #363, #364, #368, #371, #374, #376 y #379, conservadas en `.relevo/decisiones.md`.

## PF/OF PC

Unidad evaluada cfe8461/ce1c6ad/cc55cb6: runtime y corpus compatibles, con ABI explicita y rechazo de objetos mezclados. 466 objetos por variante; 244.949 omisiones reales de calculo de flags comprobadas frente a liveness desactivado. Banco emitido productor/cruce/consumidor: 2.816 registros por variante coinciden con x86; negativos detectados. No son 2.816 caminos completos del juego ni prueba de todos los sitios del corpus. 8.253 artefactos verificados por revision independiente.

[Evaluacion PC y limites](https://github.com/aignis/mele-nx2/blob/cc55cb61f34e71e4d3047b2b7d4b5dd4d20fe79c/docs/pfof-corpus-pc-evaluation.md); [banco SkipFlags](https://github.com/aignis/mele-nx2/blob/cc55cb61f34e71e4d3047b2b7d4b5dd4d20fe79c/docs/pfof-skipflags-execution.md).

El banco separado PF/OF SD paso en Horizon, run0000: ABI/OF/cruces, FP36/36 y cierres correctos. Solo cubre un hilo libnx con fibras cooperativas; no valida por si mismo runtime_thread del juego ni el contrato completo de hilos. Evidencia: `out/console/pfof-read-20261123-080256` (#357).

## JumpTables

22786c6 conserva metadata de extremo a extremo: 8.298 gates; funcion 0xfb10, sitio 0xfe52, 14 destinos incluido 0xffad. QEMU on/off: 272 comprobaciones por variante, cero diferencias; control sin metadata: 224 fallos. No eleva fallback512. El CRT supera el antiguo salto invalido, sin acreditar semantica de toda la funcion ni correccion del scheduler. Incluido en el candidato conjunto posterior.

[Regresion y procedencia](https://github.com/aignis/mele-nx2/blob/22786c64418cfda61c44bbfc6aea6abd336e2d7f/docs/jump-table-metadata-recovery.md).

## runtime_thread Horizon

Build runtime-thread-sd-1bc0e384edb72f24 de 457b552: FIXED run0000 y QUOTA run0001 pasan 22/22 cada uno, comparador salida0; report/journal concordantes, CHECK2 presente, cero NUL, identidades y cierres correctos, segunda lectura FTP verificada. QUOTA yields=1 returned=1.
Es un banco dirigido libnx con contexto y fibras: no enlaza el corpus del juego ni valida HLE completo, renderer, preempcion o hilos externos. No demuestra la causa de los 25 NUL de informes historicos: aquellos FAIL siguen siendo FAIL.

Evidencia: `out/console/runtime-thread-serialized-read-20261123-100117/REPORT.txt` (#376).
[Diseno del registro y entrega](https://github.com/aignis/mele-nx2/blob/457b5528001afa7d86e0b2142aa04130be1eed1d/docs/runtime-thread-serialized-review.md).

## GDS A3

Run0000, 35 archivos recuperados, 16 casos PASS con subgrupo32: contadores, multiconjuntos, unicidad, inactivos, guardas y negativos. Incluye variabilidad multiwave: la asignacion lane a indice difiere entre PC/Switch y compiladores. No acredita orden exacto GCN. SPIR-V precompilado: no prueba traduccion GCN en ARM64. Validacion Vulkan desactivada; binding flatbuf local no leido de vuelta. No valida consumidores de imagen ni frame del juego.

Evidencia: `out/console/gds-a3-read-20261123-081257`, identidad `E2-GDS-AB-20261123-A3-0000` (#361/#363).

## Compute f952

Build E3-F952-CACHE-ARM-v1-5062232f19a261f6, run7935531736189: traduccion GCN en dispositivo y copia compute upstream; comparacion independiente de 8.355.840 bytes con v4 sin diferencias. SHA256 del resultado: `06884e7b2adcd5db6c8a6f7f9ebb2a66e10e5e59f116dc70800b72e511917253`. Contadores 1/1/3/1/3 y cierres completos.
PASS funcional aceptado (#368); el gate textual estricto original sigue FAIL por el mensaje GetInstanceLayers con VK_SUCCESS y lista vacia. No se reescribe ese resultado. Validacion Vulkan desactivada; un caso de copia sin imagen ni frame, sin acreditar renderer general o aplicacion de estas rutas al juego. Mantener la PoC shadPS4 f952 como contexto de la integracion grafica (#377).

Evidencia: `out/console/e3-cache-read-20261123-073406/{validation.json,layer-diagnostic-review.txt}`.

## Juego

Candidato separado ME1-COMBINED-a869cb44d9001109, preparado en d50a0ea con runtime_thread real y corpus ABI compatible; link_guard con cpu_abi explicito y controles negativos. NRO SHA256 `665fcb9757ff2555d418f2b8932e7269846e1253b669c6d96f113b67eaf1d534`, comprobado de nuevo al recuperar los diagnosticos.

Usuario (#374): Press any button y Start New Career; bloqueo durante el video anterior al selector de personaje, glitches azules/rojos y cierre manual. No acredita menu completo, selector, navegacion completa o cierre de fase1. No hay captura temporal que asigne esas pantallas a un flip concreto.

Comparador endurecido: CPU_PROGRESS_ONLY. Ultimo avance HLE75499317/switches3539124/SubmitFlip1731 y 239 muestras finales iguales con heartbeat vivo. SubmitFlip no demuestra imagen correcta. GUEST_FLIP1731 se publica despues del retorno del sink sincrono: debilita una espera terminal dentro de ese sink, sin demostrar GPU idle. El fallo previo job1492 seguido de avance no identifica la causa terminal. Causa CPU/GPU/video/HLE/scheduler indeterminada. Observador opt-in 89272a7 preparado y revisado, no habilitado en el builder ni ejecutado en consola; no es una solucion probada del cuelgue.

Evidencia: `out/console/combined-final-read-20261123-100016/REPORT.txt` y `out/combined-stall-observability-20261123-101622`.
[Construccion del conjunto](https://github.com/aignis/mele-nx2/blob/d50a0ea8c4c53c570682a7897c2248de4a3d2b5a/docs/combined-game-nro-review.md); [Diagnostico y limites del observador](https://github.com/aignis/mele-nx2/blob/89272a727746b0d96b12a3e567b75dca678c10f6/docs/combined-stall-observability.md).

## Respaldo

[27 ramas publicadas y SHA verificados](e1-backup-20261123.md). Publicar una rama no significa promover el candidato ni integrarlo en master. Los binarios, volcados y artefactos locales permanecen fuera de esta entrega.
