# Protocolo de pruebas por fase (T1970)

Usar el plan vigente docs/PLAN-RENDIMIENTO.md y respetar el orden de fases; las restricciones de T1930 quedan sustituidas.

## Vista fija para comparar FPS

Seguir `docs/PLAN-RENDIMIENTO.md` y sus fases/subhitos en orden. Las restricciones antiguas de T1930 (máximo tres ejecuciones, barreras/despacho fuera, H01 pausado) quedan sustituidas por el plan vigente. No iniciar ni solicitar pruebas con estas instrucciones. La prueba C del profiler permanece separada al final y no altera el orden de fases.

Para cada comparación, fijar el mismo guardado (nombre y SHA256), escena, posición de Shepard, cámara/encuadre, resolución/modo y configuración gráfica/juego. Registrar punto de carga y hora en que se recupera el control; no mover a Shepard ni la cámara. Capturar pantalla completa con overlay legible en el mismo intervalo y mantener la vista fija durante la ventana definida por el subhito. Esta vista mide FPS comparables y no sustituye el tramo jugando exigido por F4. Registrar cualquier diferencia; guardado, encuadre, posición, escena o configuración distintos invalidan comparación entre builds. No atribuir causalidad a cocientes descriptivos ni comparar cámaras distintas.

Identificar binario por nombre, SHA256 y bytes; ejecución por build, run/sesión y metadata exacta (no solo fecha). Registrar fase/subhito, commit, configuración, guardado, hora inicio/fin, FPS y tiempos con unidad, ventana y método, errores/cierres y ruta de capturas. Ausencias: `no registrado`, nunca inferidas.

## Cinco líneas que comunica el usuario

1. **Qué lleva:** fase/subhito y nombre visible del candidato.
2. **Qué hacer:** cargar el guardado indicado y mantener posición/cámara/configuración.
3. **FPS y tiempos:** valores visibles y duración observada.
4. **Fotos:** encuadre completo y overlay legible al inicio/final indicado.
5. **Errores:** mensaje exacto, cierre o comportamiento observado. El equipo añade hashes, manifiestos, inventario y clasificación.

## Recogida con tools/sw2_ftp

Al terminar la prueba, listar `/me1/runs` con `python tools/sw2_ftp ls-batch /me1/runs --receipt <ruta>` y seleccionar por metadata exacta build/run/sesión. Descargar con `python tools/sw2_ftp get /me1/runs <directorio-local> --build <build> --session <run>`; usar `--metadata-file` si existe manifiesto esperado. Una conexión por lote, una operación cada vez y al menos 1 s entre operaciones. En error: máximo 2 reintentos, esperando 5 s; reportar el error exacto.

Antes de archivar comprobar en `manifest.sha256.json` `complete=true`, conteos, tamaños y SHA256 locales frente a valores esperados, identidad de build/run y presencia de logs/metadata. Conservar FPS, tiempos, errores, consola y telemetría. Descarga no verificada: parar, no archivar. Solo con prueba terminada y descarga verificada, ejecutar `python tools/sw2_ftp get /me1/runs <directorio-local> --build <build> --session <run> --archive --finished`; confirmar el archivado que informa la herramienta y anotar origen/destino. No subir payloads ni alterar SD.

Campos para vincular resultado: `phase`, `submilestone`, `commit`, `build`, `run/session`, `nro_name`, `nro_sha256`, `nro_bytes`, `save_name`, `save_sha256`, `scene`, `position`, `camera`, `config`, `start_utc`, `end_utc`, `fps_window`, `fps`, `frame_times`, `errors`, `manifest_path`, `download_verified`, `archive_path`, `screenshots`.
## Prueba C del profiler: referencia y candidato

Abrir `133-savedata-names-ME1.nro`, referencia de `out/133-savedata-names-prepared/133-savedata-names-ME1.nro`. SHA256 acreditado: `bdb64be6207ab7fb2566762072c8681e94cf1369e59353343dfcb673aa6d5bbe` (189616184 bytes).

Aplicar la vista reproducible y tomar la foto tras los 10 segundos. Mirar valores y mensajes del overlay y cualquier error o cierre.

### C-profiler-on133-ME1.nro

PUERTAS CONFIRMADAS (T1933): revisión T1928 e ISA ae320fd3 aprobadas; `upload-receipt-C.json` confirma entrega de C SHA256 `e0526d1fb541a3c3d8ba5a3e274096586ac8e5f9b351b5f55937eef8bf69796e` en `/switch/C-profiler-on133-ME1.nro`, SIZE remoto 189628472 bytes. C habilitada para esta prueba; arranque, captura y persistencia física pendientes de acreditar. Estos pasos proceden de `out/t1923-profiler133/compose-recipe.json`; no garantizan ausencia de cierre ni mejora de FPS.

Cuando el equipo habilite C, cargar el mismo guardado manual en Normandy, mantener el encuadre de referencia y esperar 10 segundos. Fotografiar overlay y escena con el mismo encuadre antes de activar la captura.

1. Mantener ZL+ZR+Minus al menos 1 segundo y soltar para abrir el Menú rápido.
2. Con Arriba/Abajo seleccionar la fila `ARMED Marcar Normandy 45 s [A]`. Desde Monitor inicial son tres pulsaciones Abajo, soltando entre ellas. Si aparece Avanzado, B vuelve al menú principal.
3. Comprobar ARMED y pulsar A una sola vez; soltar. La fila debe pasar a RUN. Pulsar B para cerrar el menú sin mover la cámara. No volver a marcar: se admite una captura aceptada por arranque.
4. Permanecer quieto al menos 45 segundos desde la marca, sin mover Shepard/cámara ni cambiar opciones. Reabrir con ZL+ZR+Minus durante al menos 1 segundo y comprobar DONE. Fotografiar el overlay y el encuadre completo, coincidente con la referencia.

ARMED significa preparado sin muestreo hasta una marca aceptada y owner listo; RUN indica ventana activa. DONE corresponde a COMPLETE visible, pero por sí solo no acredita persistencia del archivo. PART, FAIL u OFF invalidan la captura. PF_CONFIG y OVERLAY MARK son intentos de interfaz, no pruebas de aceptación por sí solos.

El equipo recogerá y validará el archivo sellado, footer COMPLETE, duración, muestras, pérdidas y las 20 funciones principales. El usuario solo realiza los pasos y comunica lo visible; no necesita analizar archivos. El objetivo de 100 Hz no garantiza 4500 muestras.

### Reserva de prueba C

Sin candidato asignado; no ejecutarla automáticamente. Reservarla para repetición necesaria o prueba definida por el orquestador. Comparar solo fotos de esta misma sesión con guardado y cámara idénticos. Si no coinciden, comunicar comparación inválida sin atribuir diferencias al código.

## Cinco datos de la prueba C (sección separada)

1. Nombre exacto del NRO y hora de inicio.
2. Nombre del guardado manual.
3. Fotos completas del overlay y encuadre: referencia tras 10 segundos y, en C, antes de activar y al comprobar el estado final.
4. Estado visible de C (ARMED, RUN, DONE, PART, FAIL u OFF) y valores/mensajes legibles del overlay; indicar lo no visible.
5. Si se mantuvo el encuadre sin mover Shepard y si hubo error o cierre; si cambió la vista, comunicar comparación inválida.
