# Banco runtime_thread con registro serializado: revisi?n pendiente

Entrega: out/runtime-thread-serialized-review-v3/delivery/switch.
ID nuevo: runtime-thread-sd-1bc0e384edb72f24.
FIXED: ME1-RUNTIME-THREAD-FIXED-1bc0e384edb72f24.nro, 327736 bytes,
SHA256 978000c432b10366a83cd4b328f1b5f2624cf60a93d272d467d5fd6f1ab5bcf7.
QUOTA: ME1-RUNTIME-THREAD-QUOTA-1bc0e384edb72f24.nro, 327736 bytes,
SHA256 c8370422fb744044a241eeddd89b278d3e8fd19be3082d1b362d726ba14903e0.
Solo estos dos NRO son entrega. No transferencia ni ejecuci?n Horizon nuevas.

Responde a out/inv-runtime-thread-report/REPORT.md. El fallo anterior #372 sigue
siendo FAIL: CHECK 2 ausente y 25 NUL en SD, no un PASS recuperado por inferencia.
No se atribuye una causa ra?z demostrada a newlib/libnx. Los originales 71566a6
permanecen archivados con sus 279 hashes. v1 fue un intento de empaquetado sin
BUILD expl?cito para make y fall? antes de compilar; v2 fue evaluaci?n preliminar
sin marcador temporal. Ninguno se transfiere ni sustituye la entrega v3.

Cambio limitado a los sinks del fixture y su comparador. report.txt usa FILE
privado abierto por main; no freopen ni FILE stdout/stderr compartido o dependiente
de TLS. Un mutex libnx protege apertura, setvbuf, formato, fwrite, fflush, ferror y
cierre. __wrap_printf y __wrap_puts encaminan tanto los MARK/hooks/directos de
runtime_lift como los diagn?sticos de objetos separados al mismo sink. El plegado
de printf en puts tambi?n queda cubierto. stdout sigue siendo ajeno a report.txt:
el fflush(stdout) del mark de producci?n no escribe ni cierra este report.
El hook lift_log_flush usa el mismo mutex. Cada error de formato, tama?o, escritura,
flush o cierre queda retenido; que un hook void ignore su retorno no borra el error.
La telemetr?a de userAppInit anterior a abrir el informe no intenta escribirlo.

check() conserva condiciones y labels, pero registra contador y resultado bajo
ese mutex. Antes de intentar IO del report a?ade un registro l?gico en memoria.
Tras el join del runtime OS thread, solo UI toma un snapshot de los CHECK y abre,
escribe y cierra checks.log, con descriptor y offset propios. No comparte FILE,
handle ni offset con report.txt. El journal identifica build, modo, propietario UI,
los 22 registros completos y resumen. Es independiente de la escritura del report;
no es un segundo or?culo de la condici?n l?gica. Se materializa despu?s del banco:
un crash previo puede impedir su creaci?n y siempre deja el ensayo incompleto.

Las aperturas, setvbuf, fwrite/write, fflush/ferror y fclose/close se comprueban.
write del journal completa escrituras cortas y reintenta EINTR; no se declara
completo si falta alg?n byte. failures.txt lo escribe y cierra solo UI. El marcador
se escribe en complete.partial y solo se renombra a complete.txt tras cierre
correcto. Se comprueba rename. reports_closed=1/checks_closed=1/io_errors=0 exige
?xito de ambos sinks y del resumen de fallos; no garantiza persistencia ante corte
de alimentaci?n. El archivo temporal no sustituye al marcador final.

Sem?ntica preservada: fuente de runtime_thread de producci?n sin cambios en esta
tarea, y secciones .text de los nueve objetos runtime id?nticas a 71566a6. Se siguen
inicializando los contextos en UI y activando main en el threadCreate real antes
de prologue. Guest ASM, condiciones de los 22 CHECK, una fibra, retorno0x1234 y
modo cuota1 no cambian. Los dos informes hosrun tienen la misma lista de condiciones
y resultados que los originales PC. Estos fixtures NO enlazan corpus del juego;
_fn_0x80 es la entrada ASM de prueba, no c?digo del juego. No renderer, frame o men?.

Validaci?n local, no Horizon:
- fixed y quota: comparador PASS22/22, CHECK2 presente e id?ntico en ambos registros;
  cuota yields=1 returned=1. El build usa objetos aislados y guarda fuentes/comandos.
- Omitir activaci?n conserva el negativo de seis fallos y es rechazado.
- Diez variantes de fallo de retorno inyectado en el fixture: report open/setvbuf/
  write/flush/close, journal open/write/close, failures close y marker close.
  Todas impiden complete.txt y el comparador las rechaza. No son fallos reales
  provocados en el filesystem o una reproducci?n de los NUL de Horizon.
- Con report write inyectado, el journal conserva22 CHECK y CHECK2; el report
  incompleto no se convierte en PASS. Con marker close fallido solo queda temporal.
- Comparador: dos positivos y34 negativos (36 casos). NUL en cualquiera de los
  cuatro archivos, desaparici?n de CHECK2, desacuerdo de label/journal, identidad,
  propietario, run, truncamiento, registro CHECK malformado y cierre ausente fallan.
- Los dos informes Horizon hist?ricos con NUL se releen localmente y se rechazan
  expresamente en byte169; no se modifican ni se fabrican nuevas ejecuciones.
- check_nro/no-consoleInit pasan. Los ELF confirman wraps y activate_main antes de
  call_guest_prologue; mapas sin objetos del corpus. Procedencia en build-manifest,
  static-provenance, runtime-text-preservation y review-manifest.

Reproducci?n WSL, carpeta NUEVA:
```
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
cd /mnt/v/masseffect/me1-sw2/out/wt-job-memory
python3 scripts/build_runtime_thread_sd.py --out ../NEW-serialized --hosrun /tmp/me1-hos-build/src/hosrun
python3 scripts/check_runtime_thread_report_controls.py --stage ../NEW-serialized --out ../NEW-serialized/comparator-controls
python3 scripts/seal_runtime_thread_serialized.py --stage ../NEW-serialized
```
Las pruebas de preservaci?n sem?ntica y lecturas hist?ricas adicionales de este
corte est?n en semantic-and-report-proof.json y runtime-text-preservation.json.

Gu?a Horizon tras revisi?n y autorizaci?n de transferencia:
1. No repetir los NRO originales. Verificar los hashes nuevos antes/despu?s de
   copiar; conservar archivos e informes existentes. Registrar consola, sistema,
   modo de arranque, build ID, modo fixed/quota y un solo lanzamiento por modo.
2. Ejecutar fixed una vez y quota una vez. Recuperar sin alterar bytes los CUATRO
   archivos del nuevo directorio sdmc:/me1-runtime-thread/<build>-NNNN:
   report.txt, checks.log, failures.txt y complete.txt. Conservar complete.partial
   si qued? y registrar c?mo termin? el proceso. No sustituir datos del report
   con el journal ni eliminar NUL para obtener PASS.
3. Comparar cada directorio conservando su nombre original:
```
python scripts/check_runtime_thread_sd_report.py FIXED_DIRECTORY --build-id runtime-thread-sd-1bc0e384edb72f24
python scripts/check_runtime_thread_sd_report.py QUOTA_DIRECTORY --build-id runtime-thread-sd-1bc0e384edb72f24 --quota
```
   Exigir salida0/COMPLETE_RUNTIME_THREAD_REPORT_PASS, cuatro archivos sin NUL,
   CHECK1..22 PASS concordantes en n?mero/resultado/label, owner=UI, UI/runtime tids
   distintos, build/modo/run correctos y cierre completo. Para cuota adem?s exigir
   yields=1 returned=1. La concordancia no reemplaza revisar los bytes crudos.
4. Si falta CHECK2, hay NUL, discrepancia, marcador ausente/temporal o fallo de IO,
   el resultado es incompleto/fallido aunque los contadores den22/0. Recuperar y
   preservar todo; investigar la capa inferior si el defecto persiste con el sink
   serializado. No declarar corregida la causa ra?z a partir de un PASS aislado.

Este comparador exige REPORT_VERSION2 y el journal; no sirve para acreditar los
informes hist?ricos versi?n1 sin ese archivo. Su comparador original permanece
archivado. El resultado sigue limitado a libnx runtime_thread, contextos y fibras
cooperativas de la prueba; no acredita corpus/HLE/dispatch del juego ni visuales.
