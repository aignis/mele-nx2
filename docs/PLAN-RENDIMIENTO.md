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

F0 y F1a tienen las puertas tecnicas indicadas; preparacion posterior no autoriza entrega fuera de orden.

| Tarea | Estado | Commit | Evidencia del criterio de hecho |
|---|---|---|---|
| F0 - Base133 | Tecnico PASS; Auditor comunicado T1998; fisica no atribuida | 4626c210;57a7502b | out/t1975-f0/:253 unidades,152 iguales y101 solo DWARF; out/t1980-f0/:QEMU64/check_nro/554 LOAD/3 PT_LOAD PASS; metadata/t1985/:ISA PASS. |
| 1.1 - Cuota I02 | Tecnico F1a y Thor PASS | 9c44c637;71145828 | out/t1992-f1a/link-index.json; out/t2000-thor-f1a/dispatch-receipt.json y receipt.json. |
| 1.2 - Sin profiler | Cero llamadas en ELF Switch y Thor | 9c44c637;71145828 | out/t1992-f1a/global-call-gate.json:43603762 instrucciones; out/t2000-thor-f1a/global-call-gate.json:41498311; cero bl pf_bridge. |
| 1.3 - HLE y locks | Integrada en0f17de30; excluida F1a; pendiente aprobacion conjunto F1 | 0f17de30 | out/t1987-hle-routing/receipt.json y compose-recipe.json; retenida en integration/me1 sin reset ni reversion. |
| 1.4 - Terminal y contadores | Delta c7546183 integrado T2019; bancos dirigidos PASS; fase pendiente de enlace/arranque/Thor | c7546183 | out/t1999-terminal-counters/receipt.json y compose-recipe.json; seleccionar los cinco objetos como conjunto, lift_dispatch.o sustituye la version T1987. |
| 1.5 - Fast path/libc | Integraday objetos Switch PASS T2033; fase preparada, revision/ISA/THOR-2 pendientes | fea1d058 | out/t2033-f1/: dos objetos nuevos, activacion Switch por defecto y opt-out comprobados; enlace/check_nro/QEMU64/arranque PASS; metadata/t2030/: bancos dirigidos. |
| 2.1 — Diagnóstico por objeto | Después de 1.2, E3 | — | Pendiente. |
| 2.2 — Envíos y copias | Pendiente | — | Pendiente. |
| 2.3 — Seis cambios shadPS4 | Aplicabilidad investigada en T1968; implementación pendiente | — | Ninguno acreditado como ya aplicado completo. 5240 necesita adaptar buckets; 5277 requiere RegionManager ausente. Mantener el orden y las pruebas individuales del plan. |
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
| THOR - Normandy | PASS restauracion CPU base y F1a; procesos detenidos | 7059cb85;71145828 | out/t2000-thor-f1a/receipt.json:MapNOR01 reflejado, enlaces reciprocos, transformacion exacta,52s estable,heap1GiB. No acredita rendimiento/render ni10min fisicos. |
| Preparación — Registros y vista fija | Comprobada (T1970/T1972) | b575be50 | git ls-remote origin refs/heads/entrega/1972-protocolo-plan = b575be50db2c628bf976886b16aa1af90e4a2a56. TARDE.md local/blob: SHA256 9456245b1681112b61f241a3be3fce614964e665ede74a01557a3183b7c70c4e, igualdad exacta. Cuerpo del plan anterior a la tabla idéntico a 500fa724: SHA256 3feedb5aa8e5ebc8b2ae97bd60798a2ba9f35640e2fe1774386302647255cf19. Comandos get/ls-batch contrastados con --help; sin prueba ni FTP. |
| Preparación — Referencias y aplicabilidad | Parcial (T1968); no conseguido | — | F1/F2 contrastadas con capas renderer/base133 de dee06e78; seis objetos contrastados contra out/t1958-rebuild/final-unit-results.json. Pendientes: recuento upstream F3 y ejemplos concretos de barreras F4. |
| Preparación — Publicación del plan | Comprobada (T1969) | 500fa724 | git ls-remote origin refs/heads/entrega/1969-plan-rendimiento = 500fa72400c41aa548dc17e89529ceb4cee1b0d7; git show del archivo y fuente local: SHA256 2db1b2526d7cce0aa9380a8e4e3be3c25ccc4ea674837acfa50630d5a1881e86, igualdad literal; diff-tree: solo docs/PLAN-RENDIMIENTO.md. |

| F1a - Puertas | Enlace/QEMU64/check_nro/arranque/ISA/Thor PASS; fisica pendiente | T1992/T1995/T1997/T2000 | metadata/t1997/:PASS_ISA_ONLY, no PASS global de procedencia. Por orden794 solo Thor retenia FTP; E4 asume subida por T2011. |

## Fuera de plan

Sin propuestas nuevas registradas. Ninguna línea anterior de rendimiento se reanuda por estar abierta en el tablero; debe corresponder al plan vigente.

## Precisiones de referencias (T1968)

- El texto del usuario anterior se conserva sin cambios. Las siguientes precisiones no alteran el orden de entrega ni acreditan implementación.
- Terminal: líneas 119–127 actualizan estado atómico por llamada; los registros escritos se limitan a familias seleccionadas. El lock de diagnóstico de rasterizer está en layers/00/t8_oom_diag.cpp:119; el scheduler efectivo está en layers/10/vk_scheduler.cpp:365.
- core/emulator_settings.h:11 devuelve IsCopyGpuBuffers()=true: la tercera copia PM4 está activada.
- 5240 requiere adaptar la optimización a nuestras estructuras, preservando el selector propio de solapamiento. 5112 requiere un port conjunto de fetch, especialización/serialización, recursos y memoria. 5219 requiere adaptación de buckets/LRU, imágenes, formatos y tiling, conservando GC y dirty scanner.
- 5277 no aplica aisladamente: nuestra copia usa MemoryTracker y no contiene RegionManager. Sus prerrequisitos deben acreditarse antes de implementarlo. 5796 encaja de forma aislada; 5572 requiere adaptar configuración y conservar 0 equivalente por defecto. Ninguno tiene validación Switch acreditada por esta investigación.
- La consulta de los «166 commits» de F3 devolvió HTTP403; los ejemplos concretos de F4 en ambos ports siguen sin verificar. H01, M01, T1875/T1876 y el ELF sin profiler deben comprobarse en sus tareas correspondientes.


## Adenda F1a (T1992, 2-dic-2026)

Checkpoint intermedio autorizado: solo 1.1 (cuota nativa T1977) y 1.2 (corpus T1967 y ultimo hook runtime de E3). No incluye 1.3, 1.4 ni 1.5; F1 completa sigue pendiente. Desde integration/me1/F0 se integran deltas de fuentes sin historiales divergentes. Criterio: ELF global con cero bl pf_bridge, QEMU/check_nro PASS, hashes e indice reproducible de enlace. Revision unica e ISA en paralelo y Auditor antes de FTP. El cuerpo anterior se conserva byte a byte.


## T1998: estado documental F0/F1a

| Checkpoint | Estado | Evidencia |
|---|---|---|
| F0 | Tecnico validado por Auditor segun orden T1998; ISA T1985 PASS; T1993 explica 337168 bytes .text, residuo cero. Sin prueba fisica atribuida. | out/t1980-f0/startup-dossier.json; metadata/t1985/ |
| F1a 1.1+1.2 | QEMU64/check_nro y cero bl pf_bridge PASS; objecion documental T1996 resuelta. ISA/Auditor F1a independientes. | out/t1992-f1a/ |

Renderer efectivo /tmp/me1-build/t1980/libvideocore.a; rasterizer real 8ab239535a6c67b942573ce64a0a09b282ab3cd3a1fac73cec4a20823fc04412. Referencias erroneas conservadas como historicas en expediente F0. Traspaso Thor: out/t1988-thor-handoff/handoff.json.

## T2016: corte y traspaso F1

F1a queda fijada en57a7502b mas inputs acreditados T1992/T2000, solo1.1+1.2. NRO86534861 intacto. 0f17de30 se conserva como ancestro;1.3 permanece para F1 completa. Integradas evidencias T1995,T1997 y Thor T2000; conservadas T1980,T1985,T1988,T1998. La tabla T1998 anterior es historica; esta tabla Estado incorpora ISA y Thor posteriores.

Traspaso1.4/1.5: tomar fuentes/recetas de entrega/1999-terminal-counters (1.4) y la entrega de produccion1.5 de E4 cuando sea aceptada; banco separado de E1 no sustituye produccion. Comparar deltas desde integration/me1 vigente, preservar1.3, integrar solo tareas aceptadas y registrar objetos efectivos y recibos incrementales. No componer candidato ni reutilizar el corte F1a para F1 completa. Pendientes aprobacion del conjunto F1 y sus puertas.

## T2033: candidato F1 completo

F1-runtime-ME1.nro:182743096 bytes, SHA256 f1bd614cd22b1f17075a2597d787d57e10f24311e09ed67b5f638eeba02aa264. Receta e inputs:out/t2033-f1/. Solo desde integration/me1/fea1d058, conserva1.3 y1.4 y aplica delta limpio59e6f053. Candidato para revision unica e ISA paralelas; THOR-2 antes de FTP. F1a86534861 conservado. No PASS global de procedencia por hueco heredado del corpus.


## THOR-2: perfiles y dependencias (T2049)

Perfiles derivados sin relanzar F0/F1a: metadata/tasks/T2049/profiles.json (top20 de ambos hilos y ambas fases, clasificacion por PC y costes). Se mantiene la separacion entre CPU Thor y rendimiento fisico Switch.

Correccion de interpretacion: service_lock es el SELECTOR de cerrojo por comparacion de nombres, no lift_mutex_lock. En el fuente efectivo T1931 sw_libc_shims.c compara familias y devuelve un LiftMutex*; el lock se toma fuera. Su9% del principal F0 es clasificacion activa, no espera demostrada. CAS pertenece a primitivas atomicas del runtime; sin callgraph no se conoce su llamador ni se acredita contencion.

Categorias: traducida = bloques/etiquetas ASM del guest; runtime = puentes, seleccion, atomicos, diagnostico o libc nativa; HLE = despacho/proveedor emulado; espera = mecanismo mutex/yield. Toda fila procede de cpu-clock:u EN CPU; incluso una fila espera NO mide tiempo dormido. strcmp/memcpy pueden servir a multiples llamadores: no se atribuyen exclusivamente al juego o a HLE.

Top20 F0 (porcentaje del tiempo CPU de usuario muestreado DENTRO de cada TID):

| N | Principal TID21278 | Clase | % | Envio GNM TID21319 | Clase | % |
|---|---|---|---|---|---|---|
| 1 | `service_lock.part.0` | runtime | 9.00 | `_recomp_call_shim` | runtime | 5.19 |
| 2 | `_recomp_indirect_call` | runtime | 6.60 | `_recomp_guest_context_v2` | runtime | 5.14 |
| 3 | `__aarch64_cas4_acq` | runtime | 4.85 | `__aarch64_cas4_acq` | runtime | 4.79 |
| 4 | `_recomp_guest_context_v2` | runtime | 4.40 | `service_lock.part.0` | runtime | 4.48 |
| 5 | `recomp_lookup_guest` | runtime | 3.83 | `host_shim_hit` | runtime | 3.46 |
| 6 | `_recomp_call_shim` | runtime | 3.42 | `_recomp_indirect_call` | runtime | 2.80 |
| 7 | `hle_dispatch_body` | HLE | 3.15 | `hle_dispatch_body` | HLE | 2.63 |
| 8 | `host_shim_hit` | runtime | 1.92 | `__aarch64_swp4_rel` | runtime | 2.05 |
| 9 | `__aarch64_swp4_rel` | runtime | 1.82 | `___pthread_mutex_lock` | espera | 1.83 |
| 10 | `__pthread_mutex_unlock_usercnt` | espera | 1.46 | `__aarch64_ldadd4_relax` | runtime | 1.66 |
| 11 | `___pthread_mutex_lock` | espera | 1.42 | `__pthread_mutex_unlock_usercnt` | espera | 1.61 |
| 12 | `__aarch64_ldadd4_relax` | runtime | 1.31 | `strcmp` | runtime | 1.13 |
| 13 | `me1_math_dispatch_frame` | HLE | 1.29 | `strncmp` | runtime | 1.06 |
| 14 | `strcmp` | runtime | 1.01 | `lift_hle_leave` | runtime | 1.05 |
| 15 | `lift_spin_yield_asm` | espera | 1.00 | `service_can_block.part.0` | runtime | 0.91 |
| 16 | `_recomp_indirect_jump` | runtime | 0.91 | `__memcpy_generic` | runtime | 0.90 |
| 17 | `dispatch` | HLE | 0.90 | `dispatch` | HLE | 0.82 |
| 18 | `strncmp` | runtime | 0.89 | `me1_math_dispatch_frame` | HLE | 0.77 |
| 19 | `service_can_block.part.0` | runtime | 0.85 | `lift_pm4_resume` | runtime | 0.65 |
| 20 | `L_tso_done_2660` | traducida | 0.82 | `strstr` | runtime | 0.63 |

Coste service_lock y familia CAS (todas __aarch64_cas*, no solo cas4_acq). ms/flip es estimacion de CPU USUARIO muestreada: periodo/(185s * tasa media). No multiplicar porcentaje de usuario por CPU usuario+kernel. profiles.json publica ademas limites conservadores por contadores que encierran el perfil; no hay contador exacto al inicio/fin de simpleperf en las muestras antiguas.

| Fase | Hilo | service_lock % | service_lock ms/flip estimados | CAS % | CAS ms/flip estimados |
|---|---|---|---|---|---|
| F0 | main | 9.002 | 3.838 | 5.067 | 2.160 |
| F0 | draw-submit | 4.479 | 1.961 | 5.419 | 2.373 |
| F1A | main | 11.167 | 4.222 | 6.352 | 2.401 |
| F1A | draw-submit | 5.002 | 2.000 | 6.000 | 2.398 |
| F1 | main | 0.000 | 0.000 | 1.958 | 0.541 |
| F1 | draw-submit | 0.000 | 0.000 | 3.260 | 1.128 |

Dependencia al final del frame: NO DETERMINADA. Los futex F0 observados en0x14b6217c y0x14b621dc caen en sync_changed (ELF base0x14b38570,393216 bytes). Esto acredita el array de condiciones, no el objeto guest/propietario ni una dependencia principal-dibujado. Las observaciones antiguas son del principal a1Hz, sin timestamp compartido con cada SubmitFlip y sin wait/wakeup del hilo GNM. No permiten saber quien espera a quien, ni afirmar que el futex sucede al final de frame.

Captura acotada preparada: scripts/t2049/wait_capture.c y wait-capture.json. Diagnostico separado despues de las ventanas y control sin muestreo:15s a10ms, ambos TID, syscall con direccion/PC, wchan y stat entre lecturas SubmitFlip; tiempos monotonicos antes/despues. Sin ptrace ni suspension. Maximo30s y fallo cerrado si no se puede leer el contador. Una correlacion muestreada no acredita propiedad/wakeup ni descarta esperas cortas: mantener direccion desconocida salvo relacion de objeto y orden temporal demostrados. No contaminar la tabla de rendimiento con este diagnostico.

Tabla acumulativa #797: mismas condiciones T2021 (guardado/transformacion,1GiB,30s estabilizados,3x60s con tiempo real ~60,7s, cpu-clock:u99Hz). Promedios y SD muestral de SubmitFlip/s; nunca FPS fisicos.

| Fase | Media +/- SD | CV % | Delta F0 % | Delta anterior % | Estado |
|---|---|---|---|---|---|
| F0 | 16.174 +/- 0.142 | 0.875 | +0.000 | referencia | Banco CPU | 
| F1A | 17.666 +/- 0.033 | 0.186 | +9.223 | +9.223 | Banco CPU | 
| F1 | 19.995 +/- 0.156 | 0.781 | +23.623 | +13.185 | Banco CPU | 

F1 medido sobre paquete E2 de05426a (out/t2048-thor-f1/handoff.json), con flags host ME1_FAST_HLE=1 y ME1_FAST_TIER2=1 declarados. Los contadores retirados por1.4 figuran no disponibles, nunca cero llamadas.37.863 muestras, ninguna perdida. service_lock=0 significa ninguna muestra de ese simbolo en185s, no prueba coste nulo ni elimina posibles inlines. No se asigna la mejora a una sola subfase.

CPU total usuario+kernel por SubmitFlip, media +/- SD: principal F1 34.128 +/-0.286 ms; envio GNM38.314 +/-0.142 ms; resto59.164 +/-6.979 ms. La dispersabilidad del resto se conserva (CV11,80%); no se disimula promediando todos los hilos. Perfiles F1 top20 clasificados de ambos TID en metadata/tasks/T2049/profiles.json. Los costes muestreados service_lock/CAS de la tabla son solo CPU usuario, con limites de alineacion en JSON.

Captura F1 posterior de15s: 2890 observaciones, 299 intervalos con progreso SubmitFlip, anchura maxima de lectura 495.5 us. out/t2049-f1/wait-report.json conserva estados, direcciones futex y PC por TID. Direccion causal de espera sigue UNKNOWN: no se acredita propietario/wakeup ni el orden exacto del fin de frame; no convertir muestras de syscall en duracion bloqueada.

Mapa del ELF F1 (out/t2049-f1/wait-address-map.json): esperas principales observadas en sync_changed; envio GNM mayormente en sema_changed. Tambien aparecen g_heap_lock, sema_lock, sync_lock y evf_changed. PCs resueltos a __futex_abstimed_wait_cancelable64, __lll_lock_wait y ___pthread_cond_broadcast. Compartir un array o cerrojo no prueba que un hilo espere al otro ni que esa espera cierre el frame.
