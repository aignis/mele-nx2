# NRO diagnostico de la meseta: revision previa a transferencia

Rama `e1/combined-stall-diagnostic-nro`, sobre 89272a7. Usa el constructor existente con `--stall-observer`; sin esa opcion conserva el modo combinado normal. La opcion activa LIFT_STALL_OBSERVER, LIFT_COMBINED_REVIEW y LIFT_GFX; ID nuevo `ME1-STALL-*` derivado de fuentes, manifiesto corpus, cuota y contrato diagnostico. No reutiliza el ID del candidato original.

Entrega local: `out/combined-stall-nro-review-v1` desde la raiz del proyecto. ID definitivo en `build-id.txt`; SHA del NRO en `build-manifest.json` y `delivery-manifest.json`. `review-manifest.json` sella el paquete. Sin transferencia ni ejecucion Horizon en esta entrega; requiere revision antes de copiar nada a SD.

## Contrato de construccion

Runtime y corpus ABI2 revisados del conjunto ME1-COMBINED-a869cb44d9001109. Se aplica el cambio opt-in de 89272a7, sin modificar runtime, renderer, cuotas ni esperas en este corte. LIFT_YIELD_QUOTA=1000, SPIN_YIELD=0, NORING=1, LIFT_NOLOG y politica de timer existente. Enlace planificado seguido de enlace real mediante link_guard con cpu_abi explicito. Se fijan todos los LOAD y miembros seleccionados antes/despues; el manifiesto identifica ELF, mapas, comando y linker. No acredita sustituciones transitorias restauradas durante link.

`observer-audit.json` contrasta los 466 objetos corpus con el conjunto original, incluidos los dos CNTVCT a CNTPCT de code_006; preserva los 13 objetos graficos/de contabilidad y libgcn_unique.a. Son objetos historicos del replay local, no el banco upstream f952 (#380). `compile-provenance.json` identifica herramientas y dependencias reales de make. Las fuentes runtime solo difieren del conjunto original en runtime_lift.c y lift_nro_io.c del observador. El desensamblado del ELF final demuestra la llamada desde main al observador; el accessor y la activacion anterior a prologue se comprueban sobre ese ELF.

El paquete mantiene por hash guest_image.bin, shaders.me1spk y shader-mode.txt del conjunto revisado. El dump completo `sdmc:/me1/ME1`, configuracion Vulkan, pipelines cache y recursos globales ya existentes no se sustituyen automaticamente. Registrar sus identidades al ensayar; no atribuirles hashes que este paquete no fija. Los 896 artefactos sellados del conjunto original se vuelven a comprobar y permanecen intactos.

El SDK efectivo define __SWITCH2__ mediante switch.h; counter.h queda archivado con hash y macros. Muestras: CNTPCT_EL0 y frecuencia CNTFRQ_EL0 registrada como tick_hz. WorkerMark usa conversion Switch2 de 32 ns/tick. No mezclar worker_wall_ns con CLOCK_MONOTONIC de GUEST_FLIP; si tick_hz no es 31.250.000, no calcular edades worker con esa conversion sin resolver la discrepancia. La validez de svcGetInfo sobre el handle runtime sigue pendiente de Horizon.

## Reproduccion local

Desde WSL, en este worktree y con destino NUEVO:

```sh
source /opt/devkitpro/devkita64.sh
python3 scripts/build_combined_game_nro.py --stall-observer --out ../NEW-stall
python3 scripts/audit_combined_provenance.py --stage ../NEW-stall
python3 scripts/check_combined_timer.py --stage ../NEW-stall
python3 scripts/check_combined_game_candidate.py --stage ../NEW-stall
python3 runtime/switch/test/test_stall_observer.py --out ../NEW-preflight/observer-controls
python3 scripts/test_stall_pair.py --out ../NEW-preflight/pair-controls
python3 scripts/seal_stall_candidate.py --stage ../NEW-stall --preflight ../NEW-preflight
```

Los controles locales son bancos y pruebas sinteticas, no una ejecucion del juego en consola. El constructor registra la revision de trabajo y las fuentes exactas; un commit posterior de documentacion no cambia la identidad de los objetos ya construidos.

## Ensayo Horizon tras revision

1. Verificar manifiestos del paquete y SHA del NRO antes de instalar. Title takeover, misma consola y recursos que el conjunto revisado; registrar sistema/driver/modo. No ejecutar como applet. No restaurar F22 ni sustituir recursos globales. No cambiar cuota, timeouts, esperas o renderer. Mantener diagnosticos activos; no usar el toggle durante la captura.
2. Antes de UN arranque, preservar sin sobrescribir los logs de ese ID si existen, incluidas copias raiz y /switch. `.partial` se abre en append: un archivo previo mezcla runs. Registrar una etiqueta externa unica, por ejemplo `STALL-20261123-01`, hora, ID, SHA del NRO y operaciones de archivo. No borrar informes, caches ni recursos. Repeticiones requieren etiqueta y archivos separados.
3. Grabar video externo con tiempos de Press any button, Start New Career, comienzo del video y meseta visible. Se busca reproducir lo observado; no asumir que ocurrira en el mismo flip1731 o durante el mismo clip. Si no reproduce, conservar evidencia; no fabricar una meseta usando otro run.
4. Durante la meseta y antes de cerrar, recuperar en binario `sdmc:/<build-id>.partial` a un directorio nuevo como `first.partial`. Debe incluir STALL_SAMPLE, todos sus STALL_SLOT y STALL_END io_ok=1, ademas del COMBINED_PROGRESS anterior y siguiente al grupo. Una lectura a mitad de grupo es incompleta: conservarla y recuperar otra con nombre nuevo despues del heartbeat siguiente.
5. Esperar al menos 15 s entre los grupos observados, no solo entre inicios FTP. Como el observador toma muestras cada diez heartbeats, conviene dejar 25-30 s antes de recuperar `second.partial`, y comprobar la separacion real con los ticks del grupo. Conservar ambas lecturas originales, hora/ruta/tamano/SHA y, si hay duda de integridad, una segunda lectura sin sobrescribir. No reiniciar ni cerrar entre lecturas.
6. Ejecutar sobre las dos lecturas del mismo arranque:

```sh
python3 scripts/check_stall_pair.py first.partial second.partial --build-id ID_DE_build-id.txt --run-label STALL-20261123-01 > pair.json
```

El comprobador exige un unico boot/contexto valido en cada archivo, continuidad por prefijo byte a byte, secuencias de grupos completas, suma de bloques/slots, io_ok=1, progreso adyacente coincidente, handle estable, tick_hz estable y al menos 15 s entre trailer del primer grupo e inicio del segundo. La etiqueta es externa, no un ID de run emitido por el kernel: el vinculo comprobable es el arranque unico y la continuidad append. Un reinicio, mezcla o prefijo que no coincide requiere investigacion y nuevas lecturas, no editar los logs.

Selecciona el ultimo grupo completo y acotado por progreso de cada archivo. `COMPLETE_STALL_PAIR` acredita esa ventana instrumentada: no toda la duracion del run; puede haber avance posterior. Sin grupo nuevo suficientemente separado, recuperar otra lectura con nombre nuevo. CPU invalida (cpu_rc distinto de 0 o handle cero), worker_busy o worker_valid=0 no puntuan y producen STALL_PAIR_UNKNOWN. Ceros de un registro worker invalido no significan worker terminado.

7. Tras las dos capturas, registrar salida manual/metodo/hora y recuperar .partial final, .log efectivo en raiz o /switch y los informes de crash atribuibles al ID. Conservar video y manifiesto de recuperacion. El comparador COMBINED sigue clasificando solo CPU_PROGRESS_ONLY, no menu, frame o cierre completo. No confundir LIFT_EXIT con retorno del guest.

## Interpretacion y reservas

Las lecturas son secuenciales, sin snapshot global atomico. Los campos pueden pertenecer a instantes ligeramente distintos; el grupo documenta tick_begin/tick_end y escritura posterior. Consultas, formato y escrituras SD pueden perturbar tiempos y contencion: no es un benchmark de fps. STALL_END confirma escrituras anteriores, no un commit transaccional; su ausencia o io_ok=0 deja el grupo incompleto.

Incremento de ticks CPU acredita CPU contabilizada para el runtime, sin distinguir guest, host, trabajo util o bucle. Ausencia de incremento no localiza la espera. Bloques solo cubren cruces indirectos; last_indirect nunca es PC actual. WorkerMark es la ultima marca publicada, no estado OS ni prueba de GPU idle. No inferir HLE activo ni leer estados privados del scheduler desde UI. CPU desconocida y worker ocupado permanecen desconocidos.

El retorno del sink1731 historico debilita aquella espera terminal dentro del sink; no demuestra GPU idle ni causa de meseta. Job1492 no acredita causa terminal. Logs con dispatches omitidos y buffer alternativo del renderer local no demuestran causa de glitches; colores requieren captura/readback alineado (#380). Este NRO no cambia esas rutas ni acredita f952 aplicado al juego. Ni grupos completos ni SubmitFlip permiten declarar menu completo, selector, frame correcto o fase1 terminada.

## Validacion del corte

El primer intento de auditoria esperaba una llamada directa en main y se detuvo: GNU ld emite `__lift_stall_observer_sample_veneer`. Se conserva el intento fallido; la auditoria corregida exige llamada al veneer y comprueba que su ADRP+ADD+BR resuelve a la direccion real de lift_stall_observer_sample en el ELF final. No se recompila ni se altera el NRO por esta correccion del verificador. El manifiesto final es la autoridad del paquete; el sello base conserva el hito anterior a adaptar la guia.

Los controles del comparador prueban CPU desconocida, handle ausente, worker ocupado/invalido, escritura fallida, grupos/slots/trailers perdidos o duplicados, mezcla de identidades/runs, secuencias, separacion insuficiente, progreso adyacente distinto, NUL, truncamiento, UTF-8 invalido, contexto nulo y regresion CPU. Permitir progreso despues de la ventana elegida no convierte todo el run en meseta. Los tres positivos y 21 negativos no acreditan comportamiento del kernel, SD ni concurrencia completa del juego. Se conserva el primer intento sintetico, cuya expectativa sobre progreso posterior a la ventana era demasiado restrictiva; no requirio cambio del comparador.
