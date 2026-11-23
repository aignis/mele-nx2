ï»¿# Candidato conjunto runtime/corpus para revisiÃ³n Horizon

Solo preparaciÃ³n local; no transferencia ni promociÃ³n. Evidencia y entrega en
`out/combined-game-nro-review-v3`, ID exacto en `build-id.txt`, SHA del NRO en
`build-manifest.json` y `delivery-manifest.json`. `review-manifest.json` sella
objetos, fuentes, logs, herramientas identificadas y entrega. Los intentos v1/v2 se
conserva como preparaciÃ³n descartada: todavÃ­a no activaba los diagnÃ³sticos antes
del arranque. No es la entrega.

Incluye 22786c6 y el corpus liveness-on de JumpTables, 466 objetos ABI2 en el mismo
orden del pipeline anterior. code_006 se reensambla con host_timer_patch.sed
existente (dos CNTVCT?CNTPCT); los otros 465 mantienen exactamente sus hashes PC. Runtime reconstruido con Makefile.runtime-lift y
entrada real runtime_lift.c â†’ threadCreate(runtime_thread) â†’ activaciÃ³n g_main_cpu
â†’ call_guest_prologue(_fn_0x80). No usa el guest fixture de 71566a6. Conserva ese
banco y verifica sus 279 hashes. No cambia fallback512 ni emisor ni renderer.
Los 13 objetos grÃ¡ficos/de contabilidad y libgcn_unique.a se reutilizan por hash
del enlace CPU/M1/FP; no se presentan como reconstruidos de sus fuentes.
Los objetos restantes del runtime se reconstruyen con fuentes archivadas; se
mantienen heap y IO_HLE del candidato anterior. Los dos objetos guest_context
nuevos se enlazan explÃ­citamente. La guarda cpu_abi cubre los 466 objetos y ambos
context objects realmente cargados, con polÃ­tica explÃ­cita. La polÃ­tica nueva
fija TODOS los LOAD y miembros seleccionados antes/despuÃ©s del enlace. Es evidencia
de procedencia, no equivalencia semÃ¡ntica de todo el juego.

Cuota: LIFT_YIELD_QUOTA=1000, SPIN_YIELD=0, NORING=1 y LIFT_NOLOG. La cuota se cuenta
en cruces instrumentados existentes, no instrucciones ni milisegundos. En PC con
cuota 0 habÃ­a 18 fibras RUNNABLE y espera en MutexUnlock; con 1000 ambos corpus
on/off avanzaron y registraron 577/347 SubmitFlip en pruebas con watchdog de 90 s.
Esto justifica ensayar 1000, no acredita una cuota Ã³ptima ni rendimiento comparado.
No cambia el valor por defecto de producciÃ³n. Diagnostics activados al inicio
para este candidato; no apagar con el chord de diagnÃ³stico durante la prueba.
El heartbeat de un segundo introduce IO SD y no sirve para medir rendimiento.

ReproducciÃ³n WSL, destino NUEVO:
```
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
cd /mnt/v/masseffect/me1-sw2/out/wt-job-memory
python3 scripts/build_combined_game_nro.py --out ../NEW-combined
python3 scripts/audit_combined_provenance.py --stage ../NEW-combined
python3 scripts/check_combined_timer.py --stage ../NEW-combined
python3 scripts/check_combined_game_candidate.py --stage ../NEW-combined
python3 scripts/seal_combined_game_nro.py --stage ../NEW-combined
```
El banco ABI independiente se conserva en out/combined-game-nro-abi-controls;
puede repetirse con scripts/tests/test_cpu_abi.py y directorio nuevo. Los controles
del candidato rechazan cambios de entrada/miembro, ABI incorrecto o ausente,
texto NRO alterado y logs con identidad/contexto/cuota/progreso incompletos.
La comparaci?n binaria code_006 exige exactamente dos instrucciones MRS cambiadas;
las dem?s instrucciones conservan sus bytes. check_nro, postlink y accessor ASM se aplican al ELF/NRO final. Postlink compara
segmentos y los cinco parches libgcc declarados; la cabecera completa queda fijada
por SHA. La guarda no detecta sustituciones transitorias restauradas durante link.

Tras revisiÃ³n, el orquestador decidirÃ¡ la transferencia. Entrega contiene NRO,
imagen guest y el paquete shader/modo heredado. Conservar archivos SD y logs
existentes. Verificar hashes antes y despuÃ©s de cualquier copia autorizada.
Requiere el dump existente en sdmc:/me1/ME1 y arranque con memoria suficiente
(title takeover); no ejecutar como applet de memoria limitada.

GuÃ­a de ejecuciÃ³n Horizon, todavÃ­a PENDIENTE:
1. Registrar consola, modo de arranque, versiÃ³n de sistema, ID y SHA del NRO.
   Archivar los logs de cada ejecuciÃ³n antes de repetir: .log se trunca y .partial
   se aÃ±ade. No mezclar runs ni usar informes QEMU como Horizon.
2. Recuperar sdmc:/<build-id>.partial, .log, cualquier crash report y trace.tail.
   COMBINED_BOOT acredita llegada a main; INIT_MAIN tras init_state; RUNTIME_THREAD
   acredita entrada del hilo; CONTEXT exige same_main=1 y quota=1000 antes del guest.
   Los LIFT_ARENA/IMAGE/THREAD_CREATE/THREAD_START/REGS/JUMP del .partial detallan
   el arranque. COMBINED_CONTEXT_FAIL, fallo concreto o ausencia se investigan.
3. COMBINED_PROGRESS contiene hle, switches y submitflip. switches>0 acredita
   actividad del scheduler; submitflip cuenta vo_flip aceptados desde CPU, incluidos
   los caminos SubmitAndFlip/EOP. No cuenta presentaciÃ³n GPU ni imÃ¡genes correctas.
   Los logs contienen visual=unverified. Si no hay heartbeat, conservar los Ãºltimos
   registros; no dar PASS por pantalla negra, timeout o ausencia de crash.
4. Ejecutar sobre el .partial archivado de UN run:
```
python scripts/check_combined_game_log.py RUN.partial --build-id ID_DE_build-id.txt
```
   CPU_PROGRESS_ONLY exige identidad Ãºnica, orden de arranque/contexto y progreso
   HLE/fibras/SubmitFlip. No acredita cierre, estabilidad, equivalencia GCN, frame,
   PNG o menÃº. Revisar tambiÃ©n el .log completo por fallos; el comparador solo
   clasifica el .partial y no sustituye esa revisiÃ³n.
5. Capturar por separado cualquier resultado visual y su procedencia. Anotar cÃ³mo
   se finalizÃ³ el ensayo y recuperar logs incluso tras crash. No confundir LIFT_EXIT
   del UI con cierre completo del guest/renderer ni ENTRY_DONE con menÃº funcional.

Pendientes: ejecuciÃ³n Horizon conjunta, contrato completo CPU/ABI/HLE, semÃ¡ntica
x87/MMX/LOCK amplia y renderer/frame representativo. Los PASS previos de bancos
PF/OF y runtime_thread conservan su alcance dirigido. No hay resultado visual
ni arranque Horizon del candidato por haberlo construido.

La v3 conserva un fallo de serializaci?n de Finding (namedtuple, sin __dict__)
posterior al check est?tico positivo. resume-build.py reanuda la fase de informe:
exige el mismo build ID y conserva los binarios existentes; no repite compilaci?n,
enlace ni conversi?n. Las transformaciones y dos errores de carga del propio
reanudador quedan en disco. El origen exacto del build conserva el script inicial;
la versi?n final versionada corrige la serializaci?n para pr?ximas construcciones.
El primer negativo sin etiqueta us? runtime_lift.o, que s? est? etiquetado por
incluir guest_context.h. run-controls.py corrige el control usando crash_report.o
tras exigir ausencia de etiqueta; controls-v2/results.json es el banco completo.

El ?ltimo paso de manifiesto tropez? con el gitdir Windows desde WSL. Se complet?
con finish-manifest.py: reconstruye hashes desde snapshots, exige que reproduzcan
el build ID exacto y confirma el SHA del NRO conservado. HEAD se obtuvo con Git
Windows. tooling-final contiene las correcciones de scripts para repetir en una
carpeta nueva; sources conserva las versiones exactas usadas por el build v3.
