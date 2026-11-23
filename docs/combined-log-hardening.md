# Comparador del candidato conjunto: integridad sint?ctica

Corte separado de d50a0ea, seg?n REPORT.txt de
out/e3-combined-independent-review. No recompila, enlaza, transfiere ni modifica el
NRO o su paquete. Las pruebas de logs son sint?ticas; no constituyen ejecuci?n
Horizon ni corrigen el FAIL del banco dirigido (#372).

El CLI lee bytes y decodifica UTF-8 estrictamente. Rechaza NUL en cualquier parte,
otros controles inv?lidos y archivos cuya ?ltima l?nea no termina en LF. Acepta
LF y CRLF. Examina TODOS los registros COMBINED, tambi?n los a?adidos despu?s de
una muestra v?lida: exige formato completo conocido, campos exactos, la misma
identidad y contexto no nulo de hasta 64 bits. Mantiene hitos ?nicos y ordenados,
cuota1000, progreso HLE/fibras/SubmitFlip y contadores no decrecientes. Rechaza
adem?s tokens de fallo *_UNMAPPED. No transforma bytes inv?lidos con errors=replace.
El resultado sigue siendo CPU_PROGRESS_ONLY, con visual=unverified.

Se conservan el positivo (su resultado JSON completo coincide con E3) y los
13 negativos anteriores. Los tres nuevos controles son NUL a?adido, cola sin
terminar y cpu=0x0: los 16 negativos rechazan. Se ejecutan tambi?n los cuatro
archivos exactos de E3 mediante CLI (un positivo y tres rechazos) y siete controles
de formato/UTF-8/identidad; 11 casos correctos, incluido positivo CRLF.

Evidencia: out/combined-log-hardening-review. controls/results.json contiene los
16 rechazos; log-controls/results.json identifica cada archivo, comando, salida y
hash. preservation.json confirma los 896 artefactos originales sin cambios y la
igualdad del positivo. review-manifest.json sella esta evidencia separada.
El NRO conserva SHA256
665fcb9757ff2555d418f2b8932e7269846e1253b669c6d96f113b67eaf1d534.
El manifiesto original conserva SHA256
3028570352018e3d311ab2bfa27a378f04802a745ca4f08d87f46d5742ec2683.

Reproducci?n WSL desde out/wt-job-memory, destinos NUEVOS externos al paquete:
```
python3 scripts/check_combined_game_candidate.py --stage ../combined-game-nro-review-v3 --out ../NEW-review/controls
python3 scripts/check_combined_log_controls.py --stage ../combined-game-nro-review-v3 --review ../e3-combined-independent-review --out ../NEW-review/log-controls
```
Crear primero NEW-review. Para recuperar logs reales, usar el comparador actual
del repositorio, no la copia hist?rica congelada dentro del paquete:
```
python scripts/check_combined_game_log.py RUN.partial --build-id ME1-COMBINED-a869cb44d9001109
```

Sin marcador de cierre completo, se detecta una ?ltima l?nea sin LF, un registro
COMBINED incompleto aunque tenga LF, y p?rdidas de hitos obligatorios. Tambi?n se
detectan corrupciones que incumplan formato, identidad, orden o monoton?a. No se
puede demostrar que el archivo se haya recuperado entero: cortar justo despu?s
de una l?nea v?lida, perder muestras completas opcionales o alterar datos dejando
registros sint?cticamente v?lidos puede ser indetectable. Las otras l?neas LIFT
se conservan, pero no se valida todo su esquema; una l?nea no COMBINED incompleta
que tenga LF tampoco queda garantizada. La falta de LF es un fallo de integridad,
no una demostraci?n de d?nde ocurri? el corte.

Ni EOF tras LF ni LIFT_EXIT ni ENTRY_DONE prueban cierre completo del guest,
renderer o escritura de todos los informes. Conservar bytes y hashes crudos,
revisar tambi?n .log/crash y registrar c?mo finaliz? el ensayo. La aceptaci?n
sint?ctica no demuestra ausencia de otras corrupciones, fiabilidad del sink,
correctitud del scheduler, estabilidad, frames o men?.
