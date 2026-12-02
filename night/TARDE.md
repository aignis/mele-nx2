# Prueba de la tarde (T1930)

Máximo tres ejecuciones, empezando por 133 exacto. Barreras y despacho fuera; H01 pausado. No comparar cifras de ayer con hoy.

## Vista reproducible

Desde el menú, cargar siempre el mismo guardado manual en Normandy. Mantener Energía Normal y relojes de fábrica, sin cambiar opciones. Al recuperar el control, no mover Shepard ni tocar la cámara. Esperar 10 segundos y fotografiar la pantalla completa con overlay legible y encuadre visible. Repetir el mismo guardado y configuración en C. Una cámara distinta invalida la comparación; también cambiar guardado, escena o posición. Toda repetición consume una de las tres ejecuciones. No se exigen 10 minutos en esta prueba.

## Primera: referencia 133 exacto

Abrir `133-savedata-names-ME1.nro`, referencia de `out/133-savedata-names-prepared/133-savedata-names-ME1.nro`. SHA256 acreditado: `bdb64be6207ab7fb2566762072c8681e94cf1369e59353343dfcb673aa6d5bbe` (189616184 bytes).

Aplicar la vista reproducible y tomar la foto tras los 10 segundos. Mirar valores y mensajes del overlay y cualquier error o cierre.

## Segunda: C-profiler-on133-ME1.nro

PUERTAS CONFIRMADAS (T1933): revisión T1928 e ISA ae320fd3 aprobadas; `upload-receipt-C.json` confirma entrega de C SHA256 `e0526d1fb541a3c3d8ba5a3e274096586ac8e5f9b351b5f55937eef8bf69796e` en `/switch/C-profiler-on133-ME1.nro`, SIZE remoto 189628472 bytes. C habilitada para esta prueba; arranque, captura y persistencia física pendientes de acreditar. Estos pasos proceden de `out/t1923-profiler133/compose-recipe.json`; no garantizan ausencia de cierre ni mejora de FPS.

Cuando el equipo habilite C, cargar el mismo guardado manual en Normandy, mantener el encuadre de referencia y esperar 10 segundos. Fotografiar overlay y escena con el mismo encuadre antes de activar la captura.

1. Mantener ZL+ZR+Minus al menos 1 segundo y soltar para abrir el Menú rápido.
2. Con Arriba/Abajo seleccionar la fila `ARMED Marcar Normandy 45 s [A]`. Desde Monitor inicial son tres pulsaciones Abajo, soltando entre ellas. Si aparece Avanzado, B vuelve al menú principal.
3. Comprobar ARMED y pulsar A una sola vez; soltar. La fila debe pasar a RUN. Pulsar B para cerrar el menú sin mover la cámara. No volver a marcar: se admite una captura aceptada por arranque.
4. Permanecer quieto al menos 45 segundos desde la marca, sin mover Shepard/cámara ni cambiar opciones. Reabrir con ZL+ZR+Minus durante al menos 1 segundo y comprobar DONE. Fotografiar el overlay y el encuadre completo, coincidente con la referencia.

ARMED significa preparado sin muestreo hasta una marca aceptada y owner listo; RUN indica ventana activa. DONE corresponde a COMPLETE visible, pero por sí solo no acredita persistencia del archivo. PART, FAIL u OFF invalidan la captura. PF_CONFIG y OVERLAY MARK son intentos de interfaz, no pruebas de aceptación por sí solos.

El equipo recogerá y validará el archivo sellado, footer COMPLETE, duración, muestras, pérdidas y las 20 funciones principales. El usuario solo realiza los pasos y comunica lo visible; no necesita analizar archivos. El objetivo de 100 Hz no garantiza 4500 muestras.

## Tercera: reserva

Sin candidato asignado; no ejecutarla automáticamente. Reservarla para repetición necesaria o prueba definida por el orquestador. Comparar solo fotos de esta misma sesión con guardado y cámara idénticos. Si no coinciden, comunicar comparación inválida sin atribuir diferencias al código.

## Comunicar cinco datos

1. Nombre exacto del NRO y hora de inicio.
2. Nombre del guardado manual.
3. Fotos completas del overlay y encuadre: referencia tras 10 segundos y, en C, antes de activar y al comprobar el estado final.
4. Estado visible de C (ARMED, RUN, DONE, PART, FAIL u OFF) y valores/mensajes legibles del overlay; indicar lo no visible.
5. Si se mantuvo el encuadre sin mover Shepard y si hubo error o cierre; si cambió la vista, comunicar comparación inválida.
