Plan de rendimiento. Sustituye a todo lo anterior sobre rendimiento. Sale de una auditoría externa del 133; los ficheros y líneas que cito son los de la auditoría: confirmadlos al empezar cada tarea y, si alguno no coincide, decídmelo y seguid.

CÓMO SE SIGUE
- Crea un hito «Plan de rendimiento» con un subhito por fase (F0 a F5) y, dentro, un subhito por tarea, en este orden. Toda tarea lleva su hito.
- Fija una decisión con estas reglas: (1) las fases se entregan en orden; dentro de una fase las tareas pueden ir en paralelo, y F2 puede prepararse a la vez que F1 porque toca otros ficheros; (2) no se abre ninguna línea que no esté en este plan: si alguien propone otra, se apunta en una lista «fuera de plan» y no se hace; (3) tarea atascada más de 60 minutos: se aparca con el motivo y se sigue con la siguiente de la misma fase; (4) agente libre = siguiente tarea del plan, nunca trabajo inventado; (5) una tarea se cierra con su criterio de hecho comprobado, no con un informe.
- Deja un solo recordatorio cada 30 minutos: «Compara lo que hace cada agente con el subhito en curso del plan de rendimiento. Lo que no sirva a ese subhito, páralo. Si hay agentes libres, dales la siguiente tarea del plan». Mantén el de disco y quita los demás.
- Cada fase acaba en un NRO sobre la base anterior, con las puertas de arranque de siempre, y cinco líneas para mí: qué lleva, qué hago, qué miro. Yo pruebo y os digo FPS en la vista fija.

REPARTO PARA EMPEZAR YA
- E2 sigue con F0.
- E3 empieza 1.2 y después 2.1.
- El Investigador confirma los ficheros y líneas del plan contra las fuentes y comprueba cuáles de los seis cambios de shadPS4 de 2.3 aplican sobre nuestra copia.
- E4 prepara la recogida de registros y la vista fija para mis pruebas.
- E1 sigue con la Thor según el apartado THOR; cuando la suelte, toma 1.3 y 1.4.

F0 — BASE DEL 133 (lo que hace E2 ahora)
Criterio de hecho: las unidades de runtime y renderer recompiladas desde integration/me1 coinciden por hash con los objetos del 133; las que no, listadas con el motivo. Todos los NRO del plan salen de esa rama. F1 no espera a F0 para escribir cambios, pero el NRO F1 se compone desde F0. Desde ese commit, toda rama de tarea nace de la punta de integration/me1 y una tarea no se cierra sin integrarla o descartarla.

F1 — QUITAR LASTRE DEL RUNTIME (NRO F1)
1.1 Base: el 133 con la corrección de cuota de saltos de I02 (el hilo principal no debe caer al camino lento tras 4.095 saltos; lift_threads.c:393-398, dispatch_guest.S:82-86).
1.2 Corpus sin ganchos del profiler: ningún «bl pf_bridge» en el código traducido. Usad el corpus anterior a T1214 si existe; si no, quitad el paso que los inserta. Hecho: 0 apariciones en el ELF.
1.3 Llamadas al sistema: manejador y cerrojo resueltos una vez por punto de llamada. Una llamada no pasa por los cerrojos de heap, vídeo y colas si no es suya, ni despierta a todos los hilos (lift_dispatch.c:362-364, lift_videoout.c:476, lift_equeue.c:381-384, sw_libc_shims125.c:3472-3511). Reutilizad H01 si cubre parte.
1.4 Fuera del camino normal: el registro terminal en cada entrada y salida (lift_terminal_record.c:113-128) y los contadores globales compartidos (lift_hle_calls, lift_last_shim, lift_last_site, lift_fast_hle_calls, recomp_lookup_calls); si alguno hace falta, por hilo.
1.5 Camino rápido activado de serie para memcmp, strlen, wcslen, realloc, calloc, id de hilo y contador de tiempo (hoy depende de una variable de entorno que nadie pone, lift_dispatch.c:485-505), y versiones de libc optimizadas en vez de bucles byte a byte (sw_libc_shims125.c:1407-1470).

F2 — RENDERER: LASTRE PROPIO Y PONERSE AL DÍA (NRO F2)
2.1 Quitar del camino por objeto: el fprintf de vk_pipeline_cache.cpp:759, los cerrojos de diagnóstico de vk_rasterizer.cpp:277-278 y la consulta al driver por objeto de vk_scheduler.cpp:365.
2.2 El juego no espera a que el renderer termine el lote anterior al enviar (backend.cpp:566) y las órdenes se copian una vez, no tres (lift_videocore_bridge.c:97,124; backend.cpp:557; liverpool.cpp:1379).
2.3 Traer de shadPS4, en este orden y cada uno con su prueba: #5240 (145932bf5), #5112 (c6b24ec1c), #5219 (8e23388af), #5277 (99e33b7e0), #5796 (676ea577a), #5572 (8a66adabf).
2.4 Detector de cambios: que una invalidación no borre todo lo ya revisado (vk_rasterizer.cpp:1289, t8_dirty_scanner.h:105,169).

F3 — CORPUS LIMPIO Y REPRODUCIBLE (NRO F3)
3.1 Generador sobre la punta del original (wie-project/PS4Recomp, 166 commits por delante de nuestra base) con nuestros arreglos encima, en una rama del fork.
3.2 Paridad sin llamada: nada de «bl _recomp_guest_context_v2» por cada comparación; la paridad se calcula solo donde se lee.
3.3 Regenerar los 466 objetos con ese generador, con versión y opciones anotadas en un recibo por objeto. Hecho: banco QEMU en verde y los 464 objetos sin procedencia dejan de existir.

F4 — ORDEN DE MEMORIA SOLO DONDE HACE FALTA (NRO F4)
Aviso: M01 no midió esto. Quitó DMB que solo están en el camino de accesos que cruzan 16 bytes; el camino normal (add/eor/tbz + ldapr/stlr en cada acceso fuera de la pila) no se ha tocado nunca.
4.1 Corpus con el orden de memoria desactivado salvo en las instrucciones atómicas (LOCK).
4.2 Localizar las estructuras compartidas sin cerrojo del motor (anillo de órdenes de dibujado, colas entre hilos) y protegerlas con barreras explícitas, como hacen los ports hermanos (fnvOunce, BatmanArkhamCityRecomp).
4.3 Estrés en el banco y en la Thor antes de entregar. Este NRO lo pruebo jugando un rato, no solo quieto.

F5 — ESPERAS E HILOS (NRO F5)
5.1 Mutex, condiciones y semáforos por objeto, sin cerrojo único ni despertar general (sw_libc_shims125.c:109,3475; lift_threads.c:668,747). Reutilizad el banco de semáforos de T1875/T1876.
5.2 Identificar el hilo que gasta un núcleo entero sin frames y los bucles de espera del motor (anillo lleno, espera de físicas, espera del hilo de dibujado) y hacer que cedan de verdad. Referencia: docs/performance-history.md de nebadasSwifty/masseffect-nx.
5.3 Prioridad del hilo de dibujado del juego por encima de los demás hilos del juego.

DESPUÉS, NO ANTES
Generador que emita C o C++ para las funciones calientes, y avanzar el driver (probando antes el fallo conocido al salir al menú). El piloto de C++ en curso sigue con un solo agente y no retrasa F1.

THOR (E1)
- Para llegar a Normandy, dad más memoria al juego solo en el banco de la Thor (2 GiB o lo que haga falta) y anotadlo como diferencia conocida del banco; no toquéis el límite de la consola. Mi sospecha es que allí la lectura es tan rápida que se encola descompresión más deprisa de lo que se consume; comprobadlo, pero sin frenar por ello.
- Si en una hora no está en Normandy, el banco pasa a otro agente y E1 toma 1.3 y 1.4.
- Cuando el banco llegue a Normandy, cada fase del plan se valida allí antes de subirme el NRO.

PROFILER
El NRO C queda para cuando yo pueda probarlo. Su resultado sirve para ordenar F5 y el «después», no para parar este plan.

VALIDACIÓN POR EL AUDITOR
- Guarda este plan tal cual en docs/PLAN-RENDIMIENTO.md y publícalo. Añádele al final una tabla de estado con una fila por tarea: estado, commit, y la evidencia de su criterio de hecho (comando y resultado, o ruta del recibo). La actualizas al cerrar cada subhito, antes de marcarlo como conseguido.
- Fija esta decisión, dirigida al Auditor: «Auditor: en cada auditoría valida contra docs/PLAN-RENDIMIENTO.md. (a) Por cada subhito conseguido desde tu auditoría anterior, comprueba tú mismo su criterio de hecho en el repositorio o en los artefactos, no en el informe, y di el comando y el resultado; si no se cumple, pide que se reabra. (b) Lista las tareas abiertas, ramas o NRO que no correspondan a ningún subhito del plan. (c) Comprueba que las fases se entregan en orden y que ningún agente lleva más de 60 minutos atascado sin aparcar la tarea. (d) Empieza tu conclusión con: Plan: fase en curso, tareas comprobadas de cuántas, y número de desvíos.»
- Cuando el Auditor diga que un criterio no se cumple, reabre esa tarea sin discutirlo; si crees que se equivoca, dímelo a mí con la evidencia, pero la tarea sigue abierta mientras tanto.
- Antes de subirme el NRO de cada fase, consulta al Auditor: «valida la fase contra el plan». No subas el NRO hasta tener su respuesta.

## Estado

Ningún criterio nuevo del plan está todavía acreditado. Preparar cambios de fases posteriores no autoriza entregarlas fuera de orden.

| Tarea | Estado | Commit | Evidencia del criterio de hecho |
|---|---|---|---|
| F0 — Base del 133 | En curso, E2 (T1958) | Pendiente | Comparación de unidades recompiladas pendiente; identidad histórica en out/t1955-base133/receipt.json, sin equivalencia de recompilación acreditada. |
| 1.1 — Cuota I02 | Pendiente | — | Pendiente. |
| 1.2 — Corpus sin profiler | Preparación asignada a E3 | — | Pendiente: cero llamadas bl pf_bridge en el ELF. |
| 1.3 — Resolución HLE y locks | Pendiente de E1 tras Thor | — | Pendiente. |
| 1.4 — Terminal y contadores | Pendiente de E1 tras Thor | — | Pendiente. |
| 1.5 — Fast path y libc | Pendiente | — | Pendiente. |
| 2.1 — Diagnóstico por objeto | Después de 1.2, E3 | — | Pendiente. |
| 2.2 — Envíos y copias | Pendiente | — | Pendiente. |
| 2.3 — Seis cambios shadPS4 | Comprobación de aplicabilidad asignada al Investigador | — | Pendiente: fuentes efectivas y prueba individual, en el orden indicado. |
| 2.4 — Detector de cambios | Pendiente | — | Pendiente. |
| 3.1 — Actualizar generador | Pendiente | — | Pendiente. |
| 3.2 — Paridad sin llamada | Pendiente | — | Pendiente. |
| 3.3 — Regenerar corpus | Pendiente | — | Hueco conocido conservado: 464 objetos sin versión de generador acreditada; se aborda en F3. |
| 4.1 — Orden de memoria | Pendiente | — | Pendiente. |
| 4.2 — Estructuras compartidas | Pendiente | — | Pendiente. |
| 4.3 — Estrés | Pendiente | — | Pendiente. |
| 5.1 — Sincronización por objeto | Pendiente | — | Pendiente. |
| 5.2 — Esperas activas | Pendiente | — | Pendiente. |
| 5.3 — Prioridad de dibujado | Pendiente | — | Pendiente. |
| THOR — Restauración en Normandy | En curso, E1; ampliación exclusiva del banco autorizada | — | Carga previa no acreditada; límite y diferencia del banco nuevos por registrar. |
| Preparación — Registros y vista fija | Asignada a E4 | — | Pendiente: protocolo y recogida con tools/sw2_ftp. |
| Preparación — Publicación del plan | Texto guardado; publicación pendiente | — | docs/PLAN-RENDIMIENTO.md; verificación de remoto pendiente. |

## Fuera de plan

Sin propuestas nuevas registradas. Ninguna línea anterior de rendimiento se reanuda por estar abierta en el tablero; debe corresponder al plan vigente.
