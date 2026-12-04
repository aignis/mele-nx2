# Plan de rendimiento vigente — salto a 60 FPS (T2723)

Actualización de 3-dic-2026: incorpora las decisiones #838–#840, los seis hitos autorizados #142–#147 y la propuesta documental T2711. Este apartado sustituye las precedencias anteriores, incluido el orden G→R→D, la entrega estrictamente secuencial de las antiguas F0–F5 y el aplazamiento general de GPU/driver. Los nombres F0–F5 siguientes corresponden al salto grande; los del archivo histórico conservan su significado original. No se borran resultados ni se dan por satisfechas puertas pendientes.

La base y próximo control es F4-V1+T2592, NRO `ff2f8ba0`, con su libouncevk V1 y coherencia de revisiones, cabeceras, layouts y objetos. T2592 está aceptado por reducción del principal del 7,28%; R3 queda fuera y T2698 no entra: T2707 acredita regresión CP superior a variación (#841). Conservar esos candidatos y evidencias para R0, sin repetir consola por ese resultado. GFX_DIAG OFF mide rendimiento; ON sirve solo para contadores. T2703 muestra principal 101,428→71,673 ms/frame, CP 75,356→75,442 y pared 222,828→160,585 al pasar ON→OFF: no atribuir esa diferencia a subrutas ni reabrir R3.

F0 y F1 tienen prioridad inmediata; F2 trabaja en Thor en paralelo. F3 y F4 empiezan por investigación, reutilizando lo disponible sin esperar a completar toda la traducción. Las implementaciones y su aceptación dependen de las pruebas indicadas en cada fila, no de la numeración de una fase histórica. Objetivo común: principal, CP y GPU ≤16,7 ms solapados, con margen y corrección preservada. No sumar CPU por hilo ni confundir SubmitFlip/s con FPS renderizados.

| Fase e hitos reutilizados | Trabajo y criterio medible de hecho | Puertas y estado de partida |
|---|---|---|
| F0 — Medición autónoma (#142; R0 #133, profiler #41 y lote #90) | Banco NRO optativo que cargue el mismo guardado desde menú inicial, entregue la secuencia de entrada acreditada, compruebe escena lista, emita una marca, cierre a 100 s y encadene candidatos si está soportado. Registrar identidad, configuración, tiempos, errores y timeout. Obtener captura PM4/recursos real y replay con CP medible fuera de consola, mismo caso y referencia funcional; reproducir el fallo F4-22 antes de aceptar su corrección. | R0 no acreditado: banco/captura sintéticos no bastan. T2712 aporta módulos provisionales OFF por defecto, no automatización física aceptada. T2717 aporta captura de transiciones y testigo tipado mundo/motor en marca manual; no prueba map/save/pawn/transform ni escena lista. Mantener scene_ready sin acreditar y timeout sin marca; no sustituirlo por un retardo fijo. Validación física y encadenado pendientes. |
| F1 — Solape y esperas (#143; #105 y #116–#119) | Medir principal y CP concurrentes mediante intervalos/TID/tickets, propiedad, publicación y reutilización de órdenes; corregir lifetime y señales sin introducir esperas nuevas del juego. Primera meta: pared 75–85 ms en vista comparable; registrar además CPU principal/CP, esperas y dispersión, con corrección visual y funcional. | T2709 entrega mapa preparatorio, no implementación, corrección ni solape medido. Las variantes verdes/congeladas previas no acreditan éxito. Reproducción PM4/frame3 mediante R0 antes de aceptar la corrección; conservar QEMU/check_nro/ISA/revisión antes de subir. |
| F2 — Traducción (#144; #39, #40, #42, #109–#111 y #137–#139) | Perfil de CPU propia y árboles de llamadas completos. Bifurcación ordenada: si T2721 acredita ganancia comparable superior al ruido, llevar la emisión C al generador completo y regenerar los 466 objetos, con fallback por función y clang -O2, preservando ABI y flags; si no gana, priorizar reducción del puente. Principal ≤33 ms y después ≤16,7 ms. Pendientes explícitos: #39, despacho indirecto (contador global, tabla hash equivalente al corpus completo y caché por sitio con publicación atómica coherente, medidos por separado); 3.2/#110, paridad donde se lee sin llamada de contexto por comparación; #40, recorrido HLE y locks (resolución única, imports triviales inline y retirada de locks solo con evidencia); #42, LTO aislado de runtime/HLE y video_core con enlace compatible. | Aceptación sobre el corpus completo: QEMU completo más ocho pares OFF/ON alternados en Thor, con ventanas comparables, relojes, dispersión y coste por hilo; reutilizar perfiles, bancos y generador previos. Ni el piloto C ni extractos QEMU dirigidos acreditan el corpus completo, sus 466 objetos o su equivalencia. El resultado de T2721 no se presupone. Una mejora individual comparable superior al ruido puede aceptarse (#831); 30% sigue siendo meta del hito, no resultado supuesto. Thor acredita CPU Linux, no FPS Switch. Medición física posterior sobre la base vigente. |
| F3 — Renderer (#145; #130, #134, #136 y cambios upstream #106) | Perfil CP con captura real guía selección e integración de los seis cambios shadPS4 de #106/2.3 en el orden original y cada uno con su prueba; reutilizar su alcance pendiente. Flush T351 por rangos cambiados y, solo si el perfil lo justifica, grabación multihilo. Metas CP ≤16,7 ms y coste ≤10 µs/objeto; medir CP/frame, coste por objeto y subcostes, invalidaciones, recursos, cobertura y dispersión frente al control, preservando imagen y lifetime. | Investigación primero y reutilización de video_core como conjunto; no abrir un renderer propio sustitutivo sin equivalencia acreditada. R0 y pruebas funcionales del renderer efectivo pendientes. Conservar alcance no completado de 2.3 y límites de R1/R2/R3; R3 sigue descartado con los datos actuales, sin nuevas variantes de R1 sin causa acreditada. |
| F4 — GPU y resolución dinámica (#146; #140 y G; #141 de reserva) | Vía principal: controlador de resolución dinámica del juego con objetivo 16,7 ms y señal GPU real trazada hasta su consumidor. Acreditar unidades, disponibilidad y completado de consultas, dimensiones efectivas con T633, GPU/frame, calidad y corrección. Meta GPU ≤16,7 ms. Evaluar driver solo con importación host, reserva VA y funcionalidad comprobadas. | T2711 no identifica todavía controlador ni señal de entrada. fixed720 queda aplazado como reserva: corregir recorrido completo y acreditar dimensiones antes de medirlo; no darlo por cerrado ni sustituir la vía principal. Driver compatible y ganancia física pendientes. |
| F5 — 60 FPS o más (#147; #8) | En la peor zona comparable, principal, CP y GPU ≤16,7 ms, concurrentes y con margen; acreditar FPS renderizados, estabilidad, corrección y dispersión en intervalos completos. Después comprobar límite de FPS y aprovechar margen medido. | Ningún resultado Thor, contador aislado o subida FTP acredita este objetivo. Su aceptación requiere integración validada y sesión física comparable; no reabre la antigua F5 de sincronización como trabajo independiente. |

Las pruebas físicas se agrupan en una única sesión matinal diaria (#840), con control y candidatos GFX_DIAG OFF, misma partida desde menú inicial, guardado, cámara inmóvil, ajustes y relojes 998/1007/3200. Mantener Original 1920×1080 para CPU/solape; la prueba de resolución declara explícitamente la configuración y dimensiones realmente aplicadas. Una marca, cerrar overlay antes de 5 s, ventanas 35–55/55–75/75–95 s desde la marca: intervalos completos, continuidad incluidos bordes, cadencia ≤7 s y cobertura ≥6 s, garantía geométrica común, sin interpolación ni selección por costes (#833–#834). Informar exclusiones y variación interna; aceptar reducción de principal o CP superior a esa variación aunque FPS no cambie. La automatización debe demostrar equivalencia con este protocolo; mientras no lo haga, conservar el procedimiento manual en el lote matinal. No solicitar nuevas pruebas nocturnas. Cambios de rumbo solo con datos medidos.

Propuesta T2711 incorporada a F4: Original reconoce `DynamicResolution Enabled=TRUE` y `UseFixedScale=FALSE`; fixed720 fuerza este último a TRUE. Los nombres `ApplyDynamicResolution`, `GetDynamicResolution` y `DynamicResolutionFraction` son pistas, no un controlador localizado. `RELEASE_MEM` usa `GetGpuClock64`, cuya dependencia examinada produce reloj host/TSC escalado; no acredita timestamp GPU. Las consultas Vulkan del scheduler alimentan telemetría separada, sin consumidor del juego demostrado. Siguiente puerta: enlazar consulta guest→resultado→lector y escritura de `DynamicResolutionFraction`, contrastando unidades, disponibilidad y orden de completado con Vulkan; no conectar acumulados globales ni falsear valores. Investigar antes de modificar ese recorrido.

Para cada driver candidato reutilizar y ampliar la sonda132: el CPU/import/map actual no demuestra roundtrip GPU. Exigir HOST_ALLOCATION, BDA, allocate/bind/map, copia GPU con contenido comprobado y exclusión de VA `[0xfe000000,0x100000000)` bajo asignaciones; errores explícitos y mapa de enlace, control V1 y prueba funcional antes de declarar compatibilidad. Registrar origen, revisión, licencia (o pendiente de identificar) y SHA256 calculado de cada pieza: ausencia de hash publicado o licencia aún no identificada no bloquea evaluación técnica (#839), ni convierte esa evaluación en permiso de publicación. Mantener código del juego, NRO y saves fuera de publicación.

Se conservan tests rápidos del cambio, objetos modificados con recibos de compilación y coherencia de layouts, enlace limpio, QEMU, check_nro, revisión única e ISA; cobertura parcial se declara como tal. Cada entrega compara corrección, cobertura y rendimiento con la base identificada; revisión técnica, FTP/SIZE o diseño no equivalen a aceptación física. Reutilizar evidencias válidas sin repetir bancos; ninguna entrega esencial espera mejoras opcionales. Todo trabajo se vincula a uno de estos hitos; propuestas ajenas quedan fuera de plan sin ejecutarse. Una tarea atascada más de 60 min se aparca con motivo para seguir con otra autorizada.

## Archivo histórico — precedencias y estados sustituidos

Desde aquí se conserva íntegro el documento previo como evidencia de resultados, alcance y puertas de cada entrega. Las expresiones «vigente», «en orden», «pendiente» y «sustituye» de este archivo describen su fecha histórica: no prevalecen sobre las seis fases anteriores. No se eliminan pendientes ni se convierten implementaciones parciales en aceptadas; las nuevas fases reutilizan los hitos originales indicados.

> Referencia vigente T2695 / decisiones835-836: F4-V1+T2592 `ff2f8ba0` sustituye F4-V1; mejora principal aceptada7,28% (#831/#833). R3 fuera. Emisor C y proximos controles parten de esta base. Antes de priorizar el regimen232ms comparar un unico run de la nueva base con GFX_DIAG OFF; [guia activa](../metadata/tasks/T2695/guide.json). Receta e identidades: metadata/tasks/T2695/identity.json.

> T2678 corrige el ancla de T2677: Marcar tramo una vez, cerrar overlay antes de5s, esperar hasta35s y medir35-95s desde la marca. Extractor automatico; ningun tick solicitado al usuario. [Guia activa](../metadata/tasks/T2677/guide.json).

> Protocolo activo decision833/T2677: [guia unica F4-V1 ? T2592 ? R3](../metadata/tasks/T2677/guide.json). Misma partida desde menu inicial, sin mover camara; controles anteriores invalidados. Slot Normandy pendiente de identificar; no se infiere. Espera30s + tres ventanas20s; decision CPU principal/CP por frame frente a variacion interna, foto solo comprobacion.

> Enmienda vigente T2668 / decisiones830-832 (3-dic-2026). Prevalece sobre las referencias y estados historicos siguientes.

## Referencia vigente F4-V1

La base aceptada es F4-V1, NRO `ca6a338dd6681788d6b585af0e4794e531880e8b60aefb8f187dd87a296f6094` (122679352 bytes), compuesto por T2610 y entregado por T2615. Conserva runtime, renderer y corpus F4 `506238816c9fae32768354fa0b1a5591f562cff0`; el unico delta de enlace es libouncevk T2602 `64c0ef323fe74891ebea55cf615b26b470466bf5e2bde23a1b0bb99abbb95568`, driver `68c926c2a31b6cf05e7c10df814d878ef84247cf`. La mejora fisica aceptada es +18% en el mismo punto y relojes (decision830). [Receta vigente](../metadata/tasks/T2668/recipe.json). Se retiran del arbol activo los cambios posteriores de runtime/renderer de candidatas 2.2; sus recibos historicos permanecen como evidencia, no como receta vigente.

El diagnostico flip permanece separado: T2663 `f1cd2520781583ea2b47a206e2bf83c69dbf9062`, entrega/2663-flip-trace; T2665 `f6744be26b392f87752a413831cdc17fa599c6f1`, entrega/2665-trace-upload. NRO `fab53a0b27cd66377e5b4bf77c31e2bc074d96fdcc6d63aa5fb297e6d5b11100`, recibo persistente `out/t2665/ftp.json`. No se incorpora a F4-V1. La prioridad es recoger y analizar esa traza; no ampliar variantes R1 sin causa acreditada. R3 se descarta si los datos actuales no acreditan reduccion de CP. Crash desde pausa fuera del alcance actual (decision832).

D admite mejoras individuales superiores al ruido con correccion preservada; 30% sigue siendo la meta del hito (831). CPU se acepta por ventanas comparables de principal/CP aunque FPS no cambie (832); no atribuir ganancia a ventanas inestables. T2592 requiere su comparacion sobre F4-V1 antes de incorporarse. G sigue aplazado, con fixed720 completo y dimensiones pendientes; GPU/driver son lineas activas (826-827). Estos estados sustituyen las prioridades historicas inferiores sin declarar cerrados los hitos pendientes.

Reconciliacion documental y de fuentes: sin compilacion, enlace, Thor, repeticion de puertas ni subida NRO. QEMU/check_nro/ISA y revision unica T2614 se conservan mediante T2610/T2615; la procedencia heredada sigue parcial, sin PASS global fuente-objeto.

---

> Enmienda vigente T2532 / decisión821 (3-dic-2026): el orden de trabajo es G1 → R0–R3 → D1–D3, sobre F4. El apartado siguiente prevalece sobre el reparto inicial, «DESPUÉS, NO ANTES» y los estados históricos posteriores. F5 queda aparcado; F2–F4 conservan sus pendientes. Ninguna candidata se declara optimización aceptada por esta actualización.

## Enmienda821: G, R y D (T2532)

Referencia común: F4 exacto `506238816c9fae32768354fa0b1a5591f562cff0`, con coherencia de revisión, cabeceras, layouts y objetos acreditada. La referencia física es Original 1920×1080, misma vista y ajustes, relojes 998/1007/3200. Las líneas G/R/D no esperan a2.2. Se conserva el alcance pendiente de F2 (incluido2.3 completo), F3 (incluidas3.2/3.3) y F4: entrega, bancos o diseño no sustituyen validación física ni aceptación. F5/5.1–5.3 queda aparcado; no se abre trabajo nuevo en esa fase.

2.2 queda limitado al diagnóstico2/2 autorizado por820/821, sin más variantes: primero coherencia frente a F4; si coincide, espera al ticket tras cada envío. El resultado decide entre corregir lifetime con reproducción en banco o aparcar y volver a F4 sin causa clara. No se mezcla2.2 con G1 ni se bloquea G/R/D por este diagnóstico.

Criterios comunes: tests rápidos, compilación coherente de los objetos modificados, enlace limpio, QEMU, check_nro, revisión única e ISA antes de subir. Auditoría en paralelo o después de FTP según811. Para renderer THOR-2 no aplica; la validación gráfica se hace en Switch2 según804. Cada cambio conserva corrección y exige mejora medida de CPU o memoria frente a referencia comparable para aceptación805; los bancos PC y Thor tienen alcance limitado a su entorno. No se atribuye ganancia por transferencia FTP, configuración solicitada o PASS técnico.

| Paso, en orden | Trabajo y criterio de hecho | Estado y evidencia disponible |
|---|---|---|
| G1 — fixed720 | F4+arreglo de carga del overlay T2510, aislado y sin2.2. Comparar Original1080 y fixed720 con mismo guardado, vista, ajustes y relojes; registrar configuración realmente aplicada y dimensiones físicas de attachment/view, viewport/scissor y presentación. Exigir observación efectiva de1280×720 donde corresponda; ni resolution=1 ni el transformador demuestran la resolución real. Comparar FPS, CPU/memoria y corrección visual en ventanas equivalentes; distinguir reducción de resolución de mejora a igual calidad. | Candidata T2520/8ee49a7b y auditoría incremental T2527/979e6548 preparadas; prueba física y aceptación pendientes. Recibos en metadata/tasks/T2520/receipt.json y metadata/tasks/T2527/receipt.json en sus ramas publicadas; evidencias out/t2520-fixed720/ y out/t2527-fixed720-isa/. RESOLUTION/T672 está en el log de sesión; dimensions-T633.log se extrae de t8-telemetry.log. |
| R0 — banco PM4 real | Reutilizar hitos28/29 y captura/replay existente con el renderer efectivo. Conservar stream real, recursos, receta, hashes y procedencia coherente T2513. Puerta: F4 PASS y reproducción del aborto F4-22 en liverpool.cpp:308 con el mismo caso. Un stream sintético no satisface R0. Si falta captura física, concretar la mínima necesaria. Ninguna subida del renderer omite esta puerta. | Pendiente; investigación T2521 conservada y captura mínima T2528 en curso. No hay captura válida ni PASS conjunto acreditado. |
| R1 — completar2.3 | Retomar sobre F4 los seis cambios shadPS4 en orden: #5240, #5112, #5219, #5277, #5796 y #5572; cada uno con su prueba y prerrequisitos acreditados. Reutilizar el trabajo existente y completar bindings/paquetes acoplados de #5219 pendientes. Validar corrección por replay R0 y Switch; medir CP/frame y coste del renderer frente a F4. | Pendiente; #5219 parcial no acredita integración completa. No se reduce el alcance de F2/2.3. |
| R2 — detector por protección de páginas | Investigar permisos, recuperación/reanudación de excepciones, granularidad, concurrencia y coste en Horizon/libnx, distinguiendo memoria propia e importada/GPU. Solo una solución con cobertura general acreditada permitiría sustituir el detector; conservar el trabajo2.4 ya integrado, sin duplicarlo. | Investigación terminada T2523/8310be6a; descartado para uso general: solo viabilidad condicional en páginas propias reprotegibles, sin cobertura general de memoria importada/GPU ni recuperación F4. Sin implementación ni candidata; pasar a R3. La presencia efectiva de2.4 y scan_ns físico comparable siguen pendientes de aceptación. |
| R3 — caché de estado por objeto | Reutilizar mecanismos shadPS4: identificar trabajo repetido, claves, invalidaciones CPU/GPU y lifetime; separar cachés existentes del delta nuevo y coordinar con bindings/paquetes R1. Implementación después de R1, replay R0 y pruebas de invalidación, reutilización y cierre; medir µs/objeto y CP/frame frente a F4, con corrección preservada. | Diseño T2524/4e99f460 terminado sobre ocho blobs F4; implementación y medición pendientes. El diseño no acredita mejora ni cierre de R3. |
| D1 — perfil y emisor C | Reutilizar hito47 y perfil físico F4; identificar aproximadamente 50 funciones calientes del hilo del juego con PC→función, identidad del hilo, cobertura y coste acumulado. Si no alcanza, entregar solo las acreditadas y el dato faltante. Localizar y fijar revisión del emisor C original anterior a octubre, reutilización, flags locales y límites de equivalencia; sin implementar en este paso. | Parcial T2522: emisor upstream dc9f7a45 de30-sep y banco T1190/68e615f4 localizados. F4 solo aporta49 muestras de slots en255,561s, sin PC→función. Perfil por función y selección fiable pendientes; no se inventan50 funciones. |
| D2 — sustitución C por perfil | Usar selección acreditada D1 y emisor existente para sustituir únicamente funciones elegidas, preservando ABI, flags y fallback de casos no soportados. Fijar generador/transformaciones y procedencia de objetos; comparar con el código F4 de las mismas funciones. | Pendiente de D1; ninguna sustitución aceptada. |
| D3 — equivalencia y filtro Thor | Exigir equivalencia del código sustituido, con casos de flags y límites acreditados, y comparación THOR-2 con condiciones idénticas, 3×60s estabilizados, dispersión, CPU por hilo/frame y SubmitFlip/s. Umbral Thor≥30% como filtro previo; registrar métrica y referencia de la mejora. Después validar en Switch frente a F4 con vista/ajustes equivalentes y corrección preservada. | Pendiente de D2. Alcanzar≥30% en Thor no acredita FPS físicos ni aceptación805; la aceptación requiere mejora comparable de CPU o memoria en consola. |

Esta enmienda documenta el rumbo autorizado y conserva las evidencias previas como históricas. No cambia candidatos, no cierra F2–F4 y no convierte estados «integrado», «diseñado» o «investigado» en optimizaciones aceptadas.

---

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
1.6 Puente HLE ligero (decision799; candidata independiente, excluida del NRO F1 y sin retrasarlo). Identificar shims sin uso vectorial/FP, empezando por escritores GNM; compilarlos con -mgeneral-regs-only y usar un puente que no guarde v0-v31. Dependencia previa: acreditar la ausencia de uso vectorial/FP en el shim y en toda su cadena de callees, incluidos caminos indirectos/callbacks, y acreditar el contrato ABI y el estado del guest que debe preservarse; los casos no acreditados conservan el puente completo. Criterio de hecho: equivalencia PASS y fila propia THOR-2 antes/despues, con peso del puente medido y condiciones identicas, dispersion y deltas frente a F0/fase anterior. No trasladar la pista CPU Thor a rendimiento fisico Switch.

F2 — RENDERER: LASTRE PROPIO Y PONERSE AL DÍA (NRO F2)
2.1 Quitar del camino por objeto: el fprintf de vk_pipeline_cache.cpp:759, los cerrojos de diagnóstico de vk_rasterizer.cpp:277-278 y la consulta al driver por objeto de vk_scheduler.cpp:365.
2.2 El juego no espera a que el renderer termine el lote anterior al enviar (backend.cpp:566) y las órdenes se copian una vez, no tres (lift_videocore_bridge.c:97,124; backend.cpp:557; liverpool.cpp:1379).
2.3 Traer de shadPS4, en este orden y cada uno con su prueba: #5240 (145932bf5), #5112 (c6b24ec1c), #5219 (8e23388af), #5277 (99e33b7e0), #5796 (676ea577a), #5572 (8a66adabf).
2.4 Detector de cambios: que una invalidación no borre todo lo ya revisado (vk_rasterizer.cpp:1289, t8_dirty_scanner.h:105,169).

F3 — CORPUS LIMPIO Y REPRODUCIBLE (NRO F3)
3.1 Generador sobre la punta del original (wie-project/PS4Recomp, 166 commits por delante de nuestra base) con nuestros arreglos encima, en una rama del fork.
3.2 Paridad sin llamada: nada de «bl _recomp_guest_context_v2» por cada comparación; la paridad se calcula solo donde se lee.
3.2a Piloto aislado autorizado (decision800), sobre F1a86534861: parchear solo sitios con flujo PF y vivacidad acreditados, conservar casos indeterminados. Sin regenerar el corpus ni retrasar F1. Candidata independiente con cuatro puertas: equivalencia PASS, check_nro PASS, ISA PASS y fila propia THOR-2 antes/despues; ninguna se infiere de los bancos de F1.
3.3 Orden vigente #810: regenerar los 466 objetos con generador/configuraci?n y transformaciones fijados, sin profiler e incorporando la paridad nueva de3.2. Inventario completo sin fallback al corpus anterior y recibo por objeto. Validar de cero en emulador, Thor con guardado real hasta Normandy y consola. Reproducir hashes hist?ricos deja de ser prerrequisito; no se declara equivalencia binaria.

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
- Decision811: consultar al Auditor en paralelo o justo despues de subir no bloquea FTP. Puertas bloqueantes: revision unica, ISA y QEMU/check_nro. Sus hallazgos se corrigen en el siguiente NRO.

## Estado

### Estado vigente T2260 (2-dic-2026)

Esta actualizaci?n sustituye las menciones hist?ricas de F2 sin NRO, #5219 en curso y F1 sin prueba f?sica de las adendas inferiores. No declara F2 completa. La entrega de un candidato, sus puertas t?cnicas y la aceptaci?n de una optimizaci?n son estados distintos: sigue siendo necesaria mejora comparable de CPU o memoria con correcci?n preservada (decisi?n805).

| Alcance | Estado actual | Evidencia y l?mites |
|---|---|---|
| F1 / 1.1?1.5 | Entregado; captura f?sica disponible | Cierre T2187 conservado; T2205 analiza el run F1 recogido en out/t2197-f1. No atribuye mejora f?sica causal a una subfase. |
| 1.6 | Descartada por orden del usuario: sin mejora, OFF | T2187; no es una optimizaci?n lograda ni trabajo pendiente de F1. |
| 3.2a | Descartada por orden del usuario: sin sitios autorizables | T2187/T2081; no es una optimizaci?n lograda. La paridad permanece dentro de F3/3.2?3.3. |
| F2 / 2.1?2.2 y subconjunto 2.3 | Candidata entregada F2-sinBucket-ME1.nro; captura f?sica disponible; fase parcial | T2181, fuente50623881; SHA256893c8909a89c535f132f70d523ab2690138ecd4b341553aa86bc4415c8b40594; [puertas y alcance](../metadata/tasks/T2181/verification.json). ISA posterior incorporada por397d86eb/T2216. Run recogido out/t2197-f2; T2205 no acredita equivalencia gr?fica ni mejora comparable. |
| F2a | Control entregable estricto: solo2.1/2.2 sobre F1 | T2191, fuentebb2f5309; F2a-21-22-ME1.nro SHA256e7e25bf65d8bde75c65201dfa8d41f21ee886b8f2a321b7c22031207f7b133cd; [recibo](../metadata/tasks/T2191/verification.json). ISA posterior T2216. Protocolo: F2 primero, F2a si falla o se ve mal; no hay medida f?sica F2a en T2205. |
| 2.3 / #5112 | Pendiente de port conjunto; correcci?n aislada conservada | T2095/T2138; los prerrequisitos de fetch/recursos/memoria no quedan sustituidos por el NRO parcial. |
| 2.3 / #5219 | Parcial; bindings pendientes, sin Picked ni BucketEntry | Decisi?n803 y T2182: no se completa el paquete acoplado por entregar F2 sinBucket/sinPicked. |
| 2.3 / #5277 | Pendiente: RegionManager y prerrequisitos | No se declara port aislado completo sobre MemoryTracker. Los seis cambios de2.3 conservan su alcance original. |
| 2.4 | Integrada y presencia en objetos enlazados contrastada; aceptaci?n f?sica pendiente | 2dd744a6 y [T2193](../metadata/t2193/verification.json). No duplicar implementaci?n; medir scan_ns antes/despu?s en ventanas comparables. F2a mantiene su alcance estricto. |
| Diagn?stico ABI2 / F1?F5 | Entrega parcial de medici?n; no optimizaci?n aceptada | T2248/1f653dab: composici?n y puertas; T2257/c149b04a: incorporaci?n ISA exacta, [recibo](../metadata/tasks/T2257/verification.json). Falta run f?sico recogido/verificado y an?lisis T2238. COMPLETE solo acredita integridad; no prueba causalidad ni autoriza adelantar F5. |
| F3 / 3.1-3.3 | Entregado; 3.3 pendiente fisico, 3.2 incompleto | T2309/T2324:466 objetos+dispatch; enlace, check_nro, global_gate, QEMU64 dirigido, revision e ISA PASS. FTP T2321 SIZE171446328; cfg0 descargado y comprobado. 773583 llamadas pendientes en3.2. |

T2252 aprobo T2248/1f653dab como PARTIAL_DIAGNOSTIC, condicionado a ISA y cfg0 (registro Relevo2-dic22:46; tablero T2252). ISA posterior PASS_ISA_ONLY incorporada por T2257/c149b04a. No acredita cobertura universal de hilos/esperas, identidad de nativos no registrados, predicados ni lifecycle renderer. Notificar no prueba despertar; GNM/batch/frame no demuestra causalidad. COMPLETE solo acredita transporte; no ruta critica ni rendimiento fisico.

### Contraste retrospectivo T2268

Auditoria registrada2-dic23:02: F2/c9856893, F2a/d2359677 y diagnostico/1f653dab pasan validacion tecnica; no exige retirar ni recompilar NRO. F2 sigue parcial; quedan cuatro incumplimientos procedimentales. El resumen disponible no los enumera: no se declara su subsanacion ni se sustituye el dictamen integro. Decision811: Auditor no bloquea FTP.

F3: T2258/46ce8899 prepara466/466 sin fallback; T2262/d1a180df acredita seis objetos nuevos OFF, reservando cierre CPU/ABI y corpus/contrato E1. Sin repetir bancos, ocupar Thor ni modificar el diagnostico.

### Medidas f?sicas descriptivas T2205 y cobertura T2211

Fuente: [T2205](../metadata/t2205/verification.json), out/t2205-physical/{analysis.json,windows.csv}; diez ventanas133/F1/F2 con duraci?n y dispersi?n por intervalo. Se reproducen sus valores sin repetir la recogida ni los bancos. Publicaciones/s no garantiza FPS mostrados. No hay equivalencia fotogr?fica ni escena estacionaria acreditada; los deltas comparables siguen nulos. Las c?maras y condiciones distintas impiden atribuir diferencias a las optimizaciones.

| Build / secuencias | Duraci?n s | Publicaciones/s | CPU principal ms/frame | CPU renderer ms/frame | GPU ms/frame | scan_ns/frame |
|---|---|---|---|---|---|---|
| 133 run1 late [52, 56] | 20.965 | 5.390 | 176.124 | 64.947 | 34.547 | 16897457.558 |
| 133 run2 late [78, 84] | 31.439 | 4.962 | 192.160 | 31.128 | 20.470 | 7339304.000 |
| F1 [3, 10] | 36.498 | 28.139 | 21.982 | 1.558 | 2.895 | 0.000 |
| F1 [18, 29] | 57.606 | 26.872 | no medido | 2.140 | 2.959 | 0.000 |
| F1 [34, 36] | 10.493 | 3.812 | 115.000 | 123.225 | 50.207 | 9992790.400 |
| F1 [43, 46] | 15.724 | 4.007 | 114.492 | 130.095 | 48.009 | 22217385.143 |
| F2 [3, 10] | 36.473 | 28.130 | 21.887 | 1.404 | 2.889 | 0.000 |
| F2 [21, 29] | 41.923 | 26.835 | no medido | 1.694 | 2.960 | 0.000 |
| F2 [35, 42] | 36.660 | 4.965 | 105.066 | 77.280 | 48.275 | 14553474.637 |
| F2 [55, 60] | 26.213 | 5.455 | 105.685 | 69.895 | 53.425 | 13495349.483 |

CPU principal/renderer es tiempo consumido por hilo; no se suma para deducir tiempo de frame. Las lecturas principales cero sin validez quedan ?no medido?; CP puede conservar el delta anterior ante fallo de lectura. GPU/frame agrega consultas completadas as?ncronamente y no representa latencia cr?tica del frame; scan_ns mide tiempo transcurrido del detector, no CPU consumida. Dispersi?n y CV de cada ventana est?n en el recibo T2205; no son tres ensayos equivalentes ni sustituyen THOR-2.

[T2211](../metadata/t2211/verification.json):456 filas de las ocho ventanas F1/F2; SAMPLER solo registra top4 guest. Ausencia no significa cero CPU; faltan inventario completo y generaciones/TID acreditados para todos los hilos. El slot15 hist?rico retorn? antes de las ventanas finales: no identifica al emisor GNM actual ni permite trasladar la identidad de Thor. Las esperas principales y el subconjunto de audio no cubren todos los hilos. No se deduce tiempo bloqueado por resta ni direcci?n causal por compartir objeto; la ruta cr?tica queda no medida hasta testigos suficientes del diagn?stico.


Estado vigente T2187 (orden del usuario): 1.1?1.5, F1a y F1 hechos. 1.6: ?sin mejora, queda OFF?; cierre de la candidata independiente, sin declararla optimizaci?n aceptada. Piloto 3.2a: ?sin sitios autorizables?; cerrado sin candidata. La paridad pendiente contin?a en F3/3.2, con sus pruebas y alcance conservados. Las adendas anteriores describen estados hist?ricos y no reabren estas tareas. F2 contin?a sin esperar esta conciliaci?n ni el trabajo de F3. La validaci?n gr?fica de F2 se har? en Switch2 seg?n decisi?n804; Linux/Xvfb y Android no bloquean la entrega. Se mantienen tests r?pidos, compilaci?n coherente, QEMU, check_nro, ISA y revisi?n ?nica. Toda aceptaci?n de optimizaci?n requiere mejora comparable de CPU o memoria con correcci?n preservada (decisi?n805); Thor no acredita rendimiento f?sico Switch.

Estado vigente T2150: F1 subido, prueba fisica pendiente; evidencia FTP/SIZE e inventario SD en metadata/tasks/T2086/. F2 conserva la biblioteca candidata76ecf39c:187 miembros,46 huecos de dependencias cerrados, sin PASS funcional conjunto. #5112 aparcado tras la correccion aislada T2095/T2138; #5219 en curso. El alcance completo de2.3 y la excepcion801 siguen vigentes; evidencias y limites abajo.

Estado vigente T2085: F1 cumple1.1-1.5, QEMU/check_nro, ISA, THOR-2 y banco exacto. Investigador T2080 cierra T2037; el dictamen definitivo del Auditor autoriza FTP; la retencion T2079 queda retirada. Evidencia final T2078/0d346434 integrada sin repetir pruebas. ISA PASS es solo ISA, no PASS global de procedencia; corpus heredado conserva sus huecos. Thor mide CPU, no rendimiento fisico Switch; strlen exige NUL accesible; direccion causal de espera UNKNOWN. Las retenciones en adendas anteriores son historicas.

F0 y F1a tienen las puertas tecnicas indicadas; preparacion posterior no autoriza entrega fuera de orden.

| Tarea | Estado | Commit | Evidencia del criterio de hecho |
|---|---|---|---|
| F0 - Base133 | Tecnico PASS; Auditor comunicado T1998; fisica no atribuida | 4626c210;57a7502b | out/t1975-f0/:253 unidades,152 iguales y101 solo DWARF; out/t1980-f0/:QEMU64/check_nro/554 LOAD/3 PT_LOAD PASS; metadata/t1985/:ISA PASS. |
| 1.1 - Cuota I02 | Hecho; cierre por orden T2187; evidencia integrada | 9c44c637;71145828 | out/t1992-f1a/link-index.json; out/t2000-thor-f1a/dispatch-receipt.json y receipt.json. |
| 1.2 - Sin profiler | Hecho; cierre por orden T2187; evidencia integrada | 9c44c637;71145828 | out/t1992-f1a/global-call-gate.json:43603762 instrucciones; out/t2000-thor-f1a/global-call-gate.json:41498311; cero bl pf_bridge. |
| 1.3 - HLE y locks | Hecho; cierre por orden T2187; evidencia integrada | 0f17de30;T2078;T2080 | metadata/tasks/T2078/receipt.json; Investigador T2080 cierra T2037. |
| 1.4 - Terminal y contadores | Hecho; cierre por orden T2187; evidencia integrada | c7546183;844e2d30;T2080 | out/t2033-f1/;metadata/t2041/;metadata/tasks/T2049/;metadata/tasks/T2078/. |
| 1.5 - Fast path/libc | Hecho; cierre por orden T2187; evidencia integrada | fea1d058;0d346434;T2080 | metadata/tasks/T2078/receipt.json: PASS_DIRECTED_CONTRACTS_ADAPTED_PLATFORM; cadenas NUL validas. |
| 1.6 - Puente HLE ligero | Sin mejora, queda OFF; candidata cerrada por orden T2187 | T2055;4461849d;hito123 | 4461849d integra el encargo y sus condiciones, no una optimizaci?n aceptada. La conclusi?n sin mejora/OFF procede de la orden vigente; no se inventa una medida ni se habilita el puente. |
| 2.1 - Diagnostico por objeto | Integrada; validacion conjunta pendiente | T2068;76ecf39c | Biblioteca F2 de187 miembros; [recibo T2147](../metadata/tasks/T2147/receipt.json):46 huecos cerrados, sin PASS funcional conjunto. |
| 2.2 - Envios y copias | Integrada; contratos T2004 PASS; validacion conjunta pendiente | T2068;T2102 | Queue/tickets CP conservados; no repetir contratos ya PASS. |
| 2.3 - Seis cambios shadPS4 | Incompleta | T2068;T2138;76ecf39c | #5240 parcial; #5112 aparcado tras correccion aislada, sin cierre completo; #5219 en curso; #5277 pendiente; #5796/#5572 presentes en T2592, pruebas dirigidas acreditadas y validación física pendiente. [Recibo T2138](../metadata/tasks/T2138/receipt.json). |
| 2.4 - Detector de cambios | Integrada; regresiones dirigidas PASS; validacion conjunta pendiente | T2093;76d7206e;32c8648e | Seis consumidores Switch compilados; no equivale a validacion grafica Linux conjunta. |
| 3.1 — Actualizar generador | Pendiente | — | Pendiente. |
| 3.2 ? Paridad sin llamada | Pendiente en F3; conserva el alcance pendiente del piloto | Orden T2187 | Cero sitios autorizables en 3.2a no acredita paridad implementada ni autoriza relajar exclusiones; F3 contin?a con an?lisis y pruebas propios. |
| 3.2a - Piloto PF aislado | Sin sitios autorizables; cerrado sin candidata | T2074/T2081;2c8e75ad;hito124 | git show 2c8e75ad:metadata/t2081/selection.json: approved_site_count=0, candidate_created=false, ZERO_APPROVED_NO_CANDIDATE. Evidencia publicada fuera de integration/me1; no se integra la rama. Paridad pendiente en F3/3.2. |
| 3.3 - Regenerar corpus y paridad | Preparaci?n T2214; generaci?n E1 pendiente | Decisi?n810 | 466 objetos nuevos, generador/configuraci?n/transformaciones fijados, sin profiler ni fallback; validaci?n nueva en emulador, Thor Normandy y consola. No exige reproducir hashes hist?ricos. |
| 4.1 — Orden de memoria | Pendiente | — | Pendiente. |
| 4.2 — Estructuras compartidas | Pendiente | — | Pendiente. |
| 4.3 — Estrés | Pendiente | — | Pendiente. |
| 5.1 — Sincronización por objeto | Pendiente | — | Pendiente. |
| 5.2 — Esperas activas | Pendiente | — | Pendiente. |
| 5.3 — Prioridad de dibujado | Pendiente | — | Pendiente. |
| THOR - Normandy y THOR-2 | Restauracion F0/F1a PASS; medidas CPU 3x60s publicadas; F1 listo para E1, aun sin medir | T2021/56bd9a51;T2048 | out/t2021-f0/,out/t2021-f1a/:16.174+/-0.142 y17.666+/-0.033 SubmitFlip/s; out/t2048-thor-f1/handoff.json. Sin inferencia de rendimiento Switch. |
| Preparación — Registros y vista fija | Comprobada (T1970/T1972) | b575be50 | git ls-remote origin refs/heads/entrega/1972-protocolo-plan = b575be50db2c628bf976886b16aa1af90e4a2a56. TARDE.md local/blob: SHA256 9456245b1681112b61f241a3be3fce614964e665ede74a01557a3183b7c70c4e, igualdad exacta. Cuerpo del plan anterior a la tabla idéntico a 500fa724: SHA256 3feedb5aa8e5ebc8b2ae97bd60798a2ba9f35640e2fe1774386302647255cf19. Comandos get/ls-batch contrastados con --help; sin prueba ni FTP. |
| Preparación — Referencias y aplicabilidad | Parcial (T1968); no conseguido | — | F1/F2 contrastadas con capas renderer/base133 de dee06e78; seis objetos contrastados contra out/t1958-rebuild/final-unit-results.json. Pendientes: recuento upstream F3 y ejemplos concretos de barreras F4. |
| Preparación — Publicación del plan | Comprobada (T1969) | 500fa724 | git ls-remote origin refs/heads/entrega/1969-plan-rendimiento = 500fa72400c41aa548dc17e89529ceb4cee1b0d7; git show del archivo y fuente local: SHA256 2db1b2526d7cce0aa9380a8e4e3be3c25ccc4ea674837acfa50630d5a1881e86, igualdad literal; diff-tree: solo docs/PLAN-RENDIMIENTO.md. |

| F1a - Puertas | Hecho por orden T2187 | T1992/T2000/T2016;9c44c637;71145828;682dc0fc | Puertas y evidencia integradas; checkpoint solo1.1+1.2. No atribuye FPS f?sicos ni mejora individual. |
| F1 - Puertas actuales | Hecho por orden T2187 | T2033/T2085/T2092;844e2d30;93ac9ec7;13cfdc03 | metadata/tasks/T2078/receipt.json y metadata/tasks/T2086/t2086-upload.json; bancos, THOR-2 y subida acreditados. No PASS global de procedencia del corpus ni atribuci?n f?sica causal. |

## Fuera de plan

Sin propuestas nuevas registradas. Ninguna línea anterior de rendimiento se reanuda por estar abierta en el tablero; debe corresponder al plan vigente.

## Precisiones de referencias (T1968)

- El texto del usuario anterior se conserva sin cambios. Las siguientes precisiones no alteran el orden de entrega ni acreditan implementación.
- Terminal: líneas 119–127 actualizan estado atómico por llamada; los registros escritos se limitan a familias seleccionadas. El lock de diagnóstico de rasterizer está en layers/00/t8_oom_diag.cpp:119; el scheduler efectivo está en layers/10/vk_scheduler.cpp:365.
- core/emulator_settings.h:11 devuelve IsCopyGpuBuffers()=true: la tercera copia PM4 está activada.
- 5240 requiere adaptar la optimización a nuestras estructuras, preservando el selector propio de solapamiento. 5112 requiere un port conjunto de fetch, especialización/serialización, recursos y memoria. 5219 requiere adaptación de buckets/LRU, imágenes, formatos y tiling, conservando GC y dirty scanner.
- 5277 no aplica aisladamente: nuestra copia usa MemoryTracker y no contiene RegionManager. Sus prerrequisitos deben acreditarse antes de implementarlo. #5796 y #5572 ya están presentes en T2592 (1322890a). [T2821](../metadata/tasks/T2821/receipt.json) acredita #5796 con guarda para tamaño cero y 19.200 consultas dirigidas PASS con ASan/UBSan. [T2830](https://github.com/aignis/mele-nx2/blob/d8476d072d514cde1515962fc7ae5c64208049bd/metadata/tasks/T2830/receipt.json) acredita estáticamente #5572, con adaptador por juego y 0 por defecto, y referencia los 1.204 casos PASS históricos de T2169 sin repetir el banco. La validación física de corrección y rendimiento de ambos sigue pendiente; estas pruebas no cierran 2.3.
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


## THOR-2 (T2021)

Se conserva literalmente todo el cuerpo anterior. Primera medida del banco CPU en Thor ff1a3e43 (2-dic-2026). No bloquea FTP de F1a. Son solicitudes SubmitFlip, no FPS renderizados ni una prueba de rendimiento Switch.

Protocolo: guardado manual SHA256 `76b321fd6b0f62715378041982ad5d2541505733a1721e94fb6faedc8d295e99`, MapNOR01, enlaces reciprocos pawn/controller y los mismos 24 bytes de posicion/rotacion restaurados en cada limite. Solo CROSS durante carga, entrada neutral despues. Estabilizacion explicita de 30 s y tres ventanas de 60 s de espera; los limites leidos secuencialmente dan unos 60,7 s reales por ventana. Se usa el tiempo real, no 60, como denominador. Heap de 1 GiB solo en el banco; runtime/corpus y huecos de procedencia heredados.

| Variante | Binario Thor SHA256 | Identidad |
|---|---|---|
| F0 | `975d4e0253998df295844ce477fb4a50e0996820b185a44321d38bd9c70539ac` | Control Thor133 + testigo T1984 (7059cb85); no es el ELF/NRO Switch F0 |
| F1A | `b963a5cd437ab5347937fdd85a62019bb4d7d0fa48887585384e4dda50d217cf` | Base57a7502b, solo1.1 +1.2; banco T2000 (71145828) |

Misma configuracion semantica y guardados, mismo observador y cpu-clock:u a99 Hz por lista explicita de TID en ambas variantes; los PC de las sondas se resuelven desde el manifest de cada ELF. Sin ITIMER_REAL/SIGALRM global. Main es el PID que entra por0x80; dibujado se identifica como el hilo de envio GNM: slot15, TID21319 en F0 y22214 en F1a, ambos corroborados por muestras `me1_gnm_dispatch`. El slot/guest_fn sin esa evidencia no identifica un renderer.

Media +/- desviacion tipica muestral (n=3); CPU incluye usuario+kernel, obtenida de schedstat por TID. Todas las filas individuales por hilo, rangos y CV quedan en results.json.

| Variante | SubmitFlip/s | CPU principal ms/flip | CPU envio GNM ms/flip | CPU resto ms/flip | HLE/flip | Fast HLE/flip | Lookup/flip |
|---|---|---|---|---|---|---|---|
| F0 | 16.174 +/- 0.142 | 50.114 +/- 0.102 | 50.626 +/- 0.351 | 67.845 +/- 4.950 | 102925.614 +/- 806.234 | 0.000 +/- 0.000 | 72872.568 +/- 218.461 |
| F1A | 17.666 +/- 0.033 | 45.836 +/- 0.225 | 46.888 +/- 0.128 | 61.135 +/- 0.432 | 101163.816 +/- 81.367 | 0.000 +/- 0.000 | 1485.698 +/- 2.021 |

Los contadores globales compartidos conservan carreras; son deltas diagnosticos descriptivos. Fast=0 corresponde a estas variantes anteriores a1.5. En1.4 y posteriores un contador retirado debe figurar no disponible, nunca como cero llamadas. El descenso de Lookup no acredita por si solo una reduccion de llamadas indirectas del juego; F1a tambien cambia los hooks del corpus y el contador no clasifica el origen de cada consulta.

Principal F0: ejecucion del80,33-81,56% de un nucleo; la cola runnable tambien se contabiliza aparte. El control de espera a1 Hz encuentra54 estados R y6 S en60 lecturas, con8 observaciones wchan que contienen futex_wait_queue_me. Las lecturas de estado/wchan/syscall son secuenciales: no se asigna duracion bloqueada a esos PCs. Si hay esperas ocasionales; el principal sigue mayoritariamente activo. service_lock ocupa9,00% de sus periodos CPU muestreados de usuario.

Sobrecoste y limites de observacion:

- F0: control posterior sin simpleperf 16.509 solicitudes/s frente a 16.174 con muestreo (-2.03%). Lector de limites: maximo 0.724 s de pared por lectura, sin suspender el proceso.
- F1A: control posterior sin simpleperf 17.909 solicitudes/s frente a 17.666 con muestreo (-1.36%). Lector de limites: maximo 0.733 s de pared por lectura, sin suspender el proceso.
- Un unico control posterior no separa sobrecoste, deriva termica y variacion temporal: esos deltas no son una correccion causal ni un limite superior demostrado. No hay A/B aleatorizado. Los limites introducen una incertidumbre de lectura secuencial del orden de0,7 s; el tiempo CPU no se toma del reloj global de senales.
- F0:38.920 muestras; F1a:38.168; cero muestras perdidas en ambos. cpu-clock:u cubre tiempo CPU de usuario, no kernel ni duracion bloqueada. Los185 s de perfil abarcan las tres ventanas y sus pequenos huecos; el top20 caracteriza ese tramo completo.
- Persisten trazas HLE y sondas de restauracion del banco, checksum de buffer/PM4 CPU y ausencia de renderer. La camara no tiene equivalencia acreditada por pixeles. La comparacion secuencial no autoriza trasladar el delta a Switch ni aislar causalidad de1.1 frente a1.2.

Top20 F0 por tiempo CPU de usuario dentro de cada TID (periodos cpu-clock:u, no numero de llamadas ni tiempo bloqueado):

| N | Principal TID21278 | % CPU usuario | Envio GNM TID21319 | % CPU usuario |
|---|---|---|---|---|
| 1 | `service_lock.part.0` | 9.00 | `_recomp_call_shim` | 5.19 |
| 2 | `_recomp_indirect_call` | 6.60 | `_recomp_guest_context_v2` | 5.14 |
| 3 | `__aarch64_cas4_acq` | 4.85 | `__aarch64_cas4_acq` | 4.79 |
| 4 | `_recomp_guest_context_v2` | 4.40 | `service_lock.part.0` | 4.48 |
| 5 | `recomp_lookup_guest` | 3.83 | `host_shim_hit` | 3.46 |
| 6 | `_recomp_call_shim` | 3.42 | `_recomp_indirect_call` | 2.80 |
| 7 | `hle_dispatch_body` | 3.15 | `hle_dispatch_body` | 2.63 |
| 8 | `host_shim_hit` | 1.92 | `__aarch64_swp4_rel` | 2.05 |
| 9 | `__aarch64_swp4_rel` | 1.82 | `___pthread_mutex_lock` | 1.83 |
| 10 | `__pthread_mutex_unlock_usercnt` | 1.46 | `__aarch64_ldadd4_relax` | 1.66 |
| 11 | `___pthread_mutex_lock` | 1.42 | `__pthread_mutex_unlock_usercnt` | 1.61 |
| 12 | `__aarch64_ldadd4_relax` | 1.31 | `strcmp` | 1.13 |
| 13 | `me1_math_dispatch_frame` | 1.29 | `strncmp` | 1.06 |
| 14 | `strcmp` | 1.01 | `lift_hle_leave` | 1.05 |
| 15 | `lift_spin_yield_asm` | 1.00 | `service_can_block.part.0` | 0.91 |
| 16 | `_recomp_indirect_jump` | 0.91 | `__memcpy_generic` | 0.90 |
| 17 | `dispatch` | 0.90 | `dispatch` | 0.82 |
| 18 | `strncmp` | 0.89 | `me1_math_dispatch_frame` | 0.77 |
| 19 | `service_can_block.part.0` | 0.85 | `lift_pm4_resume` | 0.65 |
| 20 | `L_tso_done_2660` | 0.82 | `strstr` | 0.63 |

Receta para anadir filas futuras: `scripts/t2021/recipe.json`, con scripts de preparacion, simbolos del ELF real, lanzamiento, medicion, control sin muestreo, reduccion, pruebas negativas y parada/recogida. Evidencia canonica: `out/t2021-f0/` y `out/t2021-f1a/`; cada una conserva manifest, identidad del guardado, snapshots.jsonl, resultados por hilo/ventana, cpu.perf, reportes con periodos crudos, top20, controles y log comprimido verificado por SHA256. El lector recompilado desde el blob19af371d es byte identico al usado: recibo `out/t2021-f0/read-receipt.json`. Solo instrumentos del banco y esta adenda; produccion intacta.

## T2048: paquete F1 para THOR-2

Paquete CPU enlazado, no ejecutado:out/t2048-thor-f1/handoff.json. 513 inputs; main TLS compuesto con soporte de marcas por native_tid y terminal real desactivado; tabla75320 intacta. lift_threads a89edcb7 y trampoline a979fded seleccionados. Contadores globales retirados/TLS: no disponibles, nunca cero; no se restauran en produccion. NROf1bd614c intacto.

Tabla acumulativa CPU Thor, condiciones y limites en THOR-2/T2021 anterior; dispersion es desviacion tipica muestral,n=3. F1 queda pendiente hasta restauracion y medida E1.

| Fase | SubmitFlip/s medio | Dispersion | Delta vs F0 | Delta vs anterior |
|---|---|---|---|---|
| F0 |16.174|0.142|0%|no aplica|
| F1a |17.666|0.033|+9.22%|+9.22%|
| F1 |pendiente|pendiente|pendiente|pendiente|

Estos cocientes son pistas CPU del banco, no FPS renderizados ni rendimiento fisico Switch; no separan causalidad de1.1 y1.2.



## THOR-2: interpretacion y tabla acumulativa (T2044)

Analisis exclusivamente offline de out/t2021-f0 y out/t2021-f1a. No se ha relanzado el juego. La adenda detallada T2021 y sus scripts estan publicados en56bd9a51; esta ampliacion nace de integration/me1/a52b0842 y conserva integro el cuerpo anterior.

El80-82% del principal usa UN nucleo logico como denominador: CPU ejecutada por TID / tiempo de pared. No es el80-82% de toda la CPU de Thor. En F0 el principal representa28,75-30,52% del tiempo CPU total del proceso; principal y envio GNM consumen cada uno aproximadamente0,81-0,82 nucleos. El resto agregado supera un nucleo porque suma varios TID.

| F0, TID | CPU % de un nucleo (tres ventanas) | CPU ms/SubmitFlip, media +/- SD |
|---|---|---|
| main | 80.33, 81.28, 81.56 | 50.114 +/- 0.102 |
| draw-submit | 81.78, 81.68, 82.18 | 50.626 +/- 0.351 |
| other | 117.35, 108.20, 103.52 | 67.845 +/- 4.950 |

Principal: PID/TID21278, entrada guest0x80. Envio GNM: TID21319, slot15, corroborado por muestras me1_gnm_dispatch. No confundir este hilo CPU del juego con un renderer GPU: Thor no ejecuta nuestro renderer Switch.

Costes principales F0: porcentajes de periodos cpu-clock:u DENTRO de cada TID, exclusivos por simbolo de PC, sin callgraph. No son porcentajes de pared ni duraciones de espera.

| Simbolo | Principal % CPU usuario | Envio GNM % CPU usuario |
|---|---|---|
| `service_lock.part.0` | 9.00 | 4.48 |
| `_recomp_indirect_call` | 6.60 | 2.80 |
| `__aarch64_cas4_acq` | 4.85 | 4.79 |
| `_recomp_guest_context_v2` | 4.40 | 5.14 |
| `recomp_lookup_guest` | 3.83 | fuera del top20 |
| `_recomp_call_shim` | 3.42 | 5.19 |
| `hle_dispatch_body` | 3.15 | 2.63 |
| `host_shim_hit` | 1.92 | 3.46 |
| `__aarch64_swp4_rel` | 1.82 | 2.05 |
| `___pthread_mutex_lock` | 1.42 | 1.83 |
| `__pthread_mutex_unlock_usercnt` | 1.46 | 1.61 |

Interpretacion: el mayor simbolo del principal es service_lock(9,00% de CPU usuario); tambien destacan salto indirecto(6,60%), CAS(4,85%), contexto(4,40%), lookup(3,83%) y puente HLE(3,42%). En envio GNM destacan puente HLE(5,19%), contexto(5,14%), CAS(4,79%) y service_lock(4,48%). Son costes activos de runtime/sincronizacion y candidatos dentro del plan F1; CAS, mutex y service_lock no acreditan por si solos contencion ni un propietario concreto. No sumar costes inclusivos ni atribuirlos al renderer.

Espera frente a actividad: schedstat mide ejecucion usuario+kernel y cola runnable aparte; cpu-clock:u muestrea solamente ejecucion de usuario. La observacion independiente de60 lecturas del principal encontro54 estados R y6 S, con8 wchan futex (lecturas secuenciales). Hay esperas ocasionales, pero el principal permanece mayoritariamente activo. El resto de pared tras ejecucion y cola no es una medicion exacta de bloqueo: incluye incertidumbre y periodos no clasificados. Un PC en lock representa CPU activa muestreada, no tiempo dormido.

No queda demostrado un unico hilo o funcion que limite SubmitFlip: ambos hilos estan calientes y faltan dependencias por frame, propietario del lock y traza del camino critico. Los costes anteriores identifican donde se gasta CPU; no prueban cual serializa la cadencia. No hay medicion GPU, equivalencia fisica ni atribucion causal del delta a un cambio individual.

Tabla acumulativa #797. Mismo guardado y transformacion, heap1GiB, configuracion semantica,30s de estabilizacion y3x60s de espera con denominador real (~60,7s); muestreo185s a99Hz en ambas variantes. SD muestral, n=3.

| Fase | SubmitFlip/s media +/- SD | CV % | Delta F0 % | Delta fase anterior % | Estado |
|---|---|---|---|---|---|
| F0 | 16.174 +/- 0.142 | 0.875 | +0.000 | referencia | Banco CPU, no FPS fisicos |
| F1a | 17.666 +/- 0.033 | 0.186 | +9.223 | +9.223 | Banco CPU, no FPS fisicos |
| F1 | pendiente | pendiente | pendiente | pendiente | Espera paquete valido E2; no ejecutado |

Limites conservados: trazas y sondas heredadas, contadores globales con carreras, sin equivalencia de camara por pixeles, muestreo solo usuario. El control unico posterior sin muestreo no separa sobrecoste y deriva (F0:+2,07% y F1a:+1,38% solicitudes/s frente al tramo muestreado). La mejora descriptiva F1a/F0 no es una medicion fisica Switch ni separa1.1 de1.2.

Preparacion F1: scripts/t2044/f1-pending.json fija protocolo e identidades y execute=false. out/t2039-thor-f1/blocked.json acredita BLOCKED_TLS_CONSUMERS y ausencia de ELF valido. Se espera manifiesto, ELF y recibos de E2 con consumidores TLS y observador corregidos; E1 no modifica produccion ni integra. La activacion host ME1_FAST_HLE=1/ME1_FAST_TIER2=1 debe quedar declarada. Los contadores retirados por1.4 figuraran no disponibles salvo agregador por hilo validado: no reutilizar los globales congelados del lector T2021 como cero llamadas. Resolver de nuevo simbolos/TID y corroborar envio GNM antes de medir.

Receta offline: python scripts/t2044/interpret.py RAIZ_PROYECTO out/t2044-thor-interpretation; python scripts/t2044/verify.py RAIZ_PROYECTO. Resultados y evidencia: out/t2044-thor-interpretation/interpretation.json. La fila F1 se anade solo tras recibir y validar el paquete de E2; se conserva siempre F0/F1a y se calculan ambos deltas.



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
| F0 | 16.1743 +/- 0.1415 | 0.8751 | +0.0000 | referencia | Banco CPU |
| F1a | 17.6659 +/- 0.0328 | 0.1859 | +9.2226 | +9.2226 | Banco CPU |
| F1 | 19.9952 +/- 0.1561 | 0.7808 | +23.6234 | +13.1848 | Banco CPU |
| F2 | no aplica al renderer | - | - | - | decision801 |
| F3 | 21.9478 +/- 0.0964 | 0.4392 | +35.6961 | +9.7658 | Banco CPU |
| F3-AF historical | 24.2979 +/- 0.0659 | 0.2713 | +50.2259 | +10.7075 | Banco CPU |
| F3-AF control | 23.5188 +/- 0.3512 | 1.4934 | +45.4090 | -3.2064 | Banco CPU |
| F4 measured T2396 | 26.9055 +/- 0.0483 | 0.1794 | +66.3478 | +14.4000 | Banco CPU |
| F4 final T2438 | 26.9932 +/- 0.1422 | 0.5268 | +66.8900 | +0.3259 | Banco CPU |

Actualizacion T2459: [tabla acumulativa T2452](../metadata/tasks/T2452/table.csv) y [recibo final](../metadata/tasks/T2452/result.json). Comparacion pareada vigente: F3-AF control23.5188 frente a F4 final T2438 26.9932 SubmitFlip/s, +14.7728%; CPU/frame principal -12.5132%, dibujado/envio -13.9216%, resto -19.2516%. Mismo guardado/vista/configuracion,30s+3x60s. Las filas historicas y deltas anteriores son contexto, no atribucion causal; la comparacion pareada es control frente a candidato final. Contadores retirados no disponibles, nunca cero. Solo banco CPU Thor, sin afirmar FPS ni ganancia fisica Switch. [Paquete T2455](../metadata/tasks/T2455/receipt.json) vinculado por [T2459](../metadata/tasks/T2459/receipt.json), NRO y ELF conservados por hash: medida final completada; unicamente estres activo con testigos y audio ARM nativo/bucle de reproduccion pendientes como puertas previas a entrega. FTP no conectado ni autorizado por este recibo.

F1 medido sobre paquete E2 de05426a (out/t2048-thor-f1/handoff.json), con flags host ME1_FAST_HLE=1 y ME1_FAST_TIER2=1 declarados. Los contadores retirados por1.4 figuran no disponibles, nunca cero llamadas.37.863 muestras, ninguna perdida. service_lock=0 significa ninguna muestra de ese simbolo en185s, no prueba coste nulo ni elimina posibles inlines. No se asigna la mejora a una sola subfase.

CPU total usuario+kernel por SubmitFlip, media +/- SD: principal F1 34.128 +/-0.286 ms; envio GNM38.314 +/-0.142 ms; resto59.164 +/-6.979 ms. La dispersabilidad del resto se conserva (CV11,80%); no se disimula promediando todos los hilos. Perfiles F1 top20 clasificados de ambos TID en metadata/tasks/T2049/profiles.json. Los costes muestreados service_lock/CAS de la tabla son solo CPU usuario, con limites de alineacion en JSON.

Captura F1 posterior de15s: 2890 observaciones, 299 intervalos con progreso SubmitFlip, anchura maxima de lectura 495.5 us. out/t2049-f1/wait-report.json conserva estados, direcciones futex y PC por TID. Direccion causal de espera sigue UNKNOWN: no se acredita propietario/wakeup ni el orden exacto del fin de frame; no convertir muestras de syscall en duracion bloqueada.

Mapa del ELF F1 (out/t2049-f1/wait-address-map.json): esperas principales observadas en sync_changed; envio GNM mayormente en sema_changed. Tambien aparecen g_heap_lock, sema_lock, sync_lock y evf_changed. PCs resueltos a __futex_abstimed_wait_cancelable64, __lll_lock_wait y ___pthread_cond_broadcast. Compartir un array o cerrojo no prueba que un hilo espere al otro ni que esa espera cierre el frame.

## T2067: estado vigente tras integrar evidencias F1

Integrados solo scripts/evidencias T2041 (ISA ae148736), T2044 (interpretacion d13ef12e) y T2049 (perfiles2d66ca11), sin sus historiales ni fuentes runtime. Las menciones a paquetes F1 aun bloqueados en las adendas importadas describen su fecha historica: T2048 ya entrego a E1 el paquete CPU enlazado y auditado, out/t2048-thor-f1/handoff.json; no se ha ejecutado ni medido F1 en T2067. La tabla Estado es la referencia actual: ISA PASS, medicion THOR-2 y banco sobre objetos Switch pendientes, sin PASS global de procedencia. Los perfiles F0/F1a interpretan CPU activa muestreada, no duracion bloqueada ni rendimiento fisico Switch. Candidata F1f1bd614c conservada. 3.2a se prepara aparte sobre F1a, con las cuatro puertas propias; no retrasa F1.


## T2076: estado vigente

F1 THOR-2:19.995 +/-0.156 SubmitFlip/s; CV0.781%; delta F0 +23.623%, F1a +13.185%. Diagnostico strlen T2065 pendiente impide entrega. Las menciones anteriores a medicion pendiente son historicas; CPU Thor no acredita rendimiento fisico Switch.

| Alcance | Estado | Evidencia |
|---|---|---|
| F1 | subido, prueba fisica pendiente | metadata/tasks/T2086/t2086-upload.json; SIZE remoto182743096; SHA256 f1bd614c |
| F2:2.1/2.2/#5240 | Parcial, biblioteca76ecf39c preparada; sin PASS funcional conjunto ni NRO | [Recibo T2147](../metadata/tasks/T2147/receipt.json) |
| F2:2.3 conjunto | Pendiente; se mantiene el alcance de los seis cambios | #5112 aparcado tras correccion aislada; #5219 en curso; #5277 pendiente; #5796/#5572 presentes en T2592, pruebas dirigidas acreditadas y validación física pendiente |

T2021/19af371d completado con sus nueve scripts. T2049/5ede81e7 integrado integramente por evidencia/scripts y delta documental; sin runtime ni banco E1. T2055 ya integrado. NRO/paquete F1 y biblioteca F2 conservados; sin enlaces ni bancos repetidos.


## T2079: diagnostico strlen y banco F1

T2075/9c131bf1 identifica el SIGSEGV como entrada sin NUL accesible:42 en el ultimo byte del arena y pagina siguiente PROT_NONE; exigir strlen=1 era invalido. Positivos A,NUL y NUL final PASS por fast y fallback forzado; negativo directo UINT64_MAX PASS. No acredita aceptar cadenas sin terminador. Fixture corregido scripts/t2075/; dependencias y control historico scripts/t2065/ desde e88bac3b. Sin cambios runtime ni recompilacion del NRO.

Estado vigente F1: THOR-2 completado19.995 +/-0.156; diagnostico de la entrada resuelto, pero entrega RETENIDA hasta cierre de objecion del banco Switch exacto y recibo completo de E1. El PASS dirigido T2075 no equivale a cierre del banco ni PASS global de procedencia. NRO f1bd614cd22b1f17075a2597d787d57e10f24311e09ed67b5f638eeba02aa264 conservado. Las indicaciones anteriores de diagnostico strlen pendiente quedan sustituidas por esta espera de cierre.

## T2085: cierre documental F1

Recibo final T2078 y tres scripts reproducibles incorporados desde0d346434. Se retira la retencion T2079 por cierre T2080 de la objecion T2037. NRO f1bd614c y paquete F1 intactos; ninguna prueba o enlace repetidos. F1a: T2000 y evidencias ISA T1995/T1997 integradas mediante T2016. F1: integraciones T2019/T2025/T2027/T2031/T2033/T2048/T2055/T2067/T2076/T2077/T2079 y recibo T2078 disponibles en integration/me1 para cierre administrativo de su contenido integrado; no se convierte T2055/1.6 en implementacion completada.


## T2092: entrega FTP y diagnostico F2

Incorporados metadata/tasks/T2086/t2086-upload.json y t2086-sd-inventory.json desde92b6307d; scripts/t2082/assess.py y metadata/t2082/verification.json desdea355e97c. Transferencia F1 verificada por SIZE182743096, SHA256 local f1bd614cd22b1f17075a2597d787d57e10f24311e09ed67b5f638eeba02aa264; prueba fisica pendiente. #5112 no directamente aplicable: faltan SharpFetch/ConstructSharpFetch, Runtime/BarrierTracker y backing pages AddressSpace; ready=false. Sin produccion, compilacion, enlace ni banco repetido.

T2115 / decision801: para F2, THOR-2 no aplica al renderer. Validacion autorizada: banco Linux Xvfb/X11 con readback, puertas QEMU/check_nro/ISA/auditoria y comparacion fisica Switch2 frente a F1. Sin port Android ni recorte de F2. Mappings reales PASS con Xvfb; sesiones y profiler OFF T2106 reutilizados. La composicion PC actual sustituye backend/Liverpool: cobertura parcial, sin PASS conjunto de seis consumidores.

Estado F2 acreditado T2147/76ecf39c (actualizacion documental T2150): [recibo acumulado](../metadata/tasks/T2147/receipt.json), [correccion de siete miembros T2142](../metadata/tasks/T2142/receipt.json) y [auditoria inicial T2141](../metadata/tasks/T2141/receipt.json). Biblioteca out/t2147-f2/libvideocore-f2.a, SHA256 be0015b73be185fb6f01efe88c7c970583be3e1ca7804e31cec742caf49297e6. De los46 huecos,41 glslang quedan vinculados a T1975 y tres miembros a entradas efectivas T1958 sin cambios; fault_manager y tile_manager recompilados con vk_scheduler.h efectivo. Se conservan185 miembros por hash. Los134 heredados de T2141 conservan su limite de igualdad de dependencias Git registradas: este cierre no acredita PASS funcional conjunto, equivalencia ABI global ni rendimiento fisico.

#5112 queda aparcado tras el parser parcial T2095 integrado por T2138: [verificacion aislada](../metadata/t2095/verification.json) y [recibo de integracion](../metadata/tasks/T2138/receipt.json). Las192 pruebas y13 consumidores reutilizados no acreditan #5112 completo ni F2 conjunto; siguen pendientes sus prerrequisitos de port conjunto. #5219 esta en curso como siguiente bloque separable de2.3, sin declararlo completado. Se conserva el alcance completo autorizado de F2, incluidos los seis cambios de2.3, cada uno con su prueba. La decision801 mantiene THOR-2 como ?no aplica al renderer? y exige banco Linux Xvfb/X11 con readback, QEMU/check_nro/ISA/auditoria y comparacion fisica Switch2 frente a F1; no autoriza port Android ni recorte de F2.

## T2187: conciliaci?n administrativa y cierres posibles

Solo documentaci?n desde integration/me1; ninguna rama antigua integrada ni trabajo pendiente retirado. IDs contrastados en el estado local de Relevo, en solo lectura: plan91, F1 94, 1.1 95, 1.2 96, 1.3 100, 1.4 101, 1.5 102, 1.6 123 y piloto3.2a 124. Este documento propone cierres; no modifica el tablero.

| Hito o tarea | Cierre posible y evidencia de integraci?n o sustituci?n |
|---|---|
| 1.1 #95 y 1.2 #96; T1992/T2000/T2016 | Hechos: commits9c44c637,71145828 y682dc0fc en integration/me1; global-call-gate y dispatch-receipt citados en Estado. |
| 1.3 #100 | Hecho:0f17de30 integrado; contrato final en metadata/tasks/T2078/receipt.json incorporado por93ac9ec7. |
| 1.4 #101; T2019 | Hecho: delta c7546183 incorporado por5acdfdc9; no es necesario integrar su historial antiguo. |
| 1.5 #102; T2033 | Hecho:fea1d058 integra el delta productivo y844e2d30 sus puertas; recibo final93ac9ec7. |
| F1 #94; T2078/T2085/T2086/T2092 | Hechos:93ac9ec7 integra el recibo final T2078 y levanta la retenci?n;13cfdc03 incorpora subida T2086. T2079 queda sustituida como retenci?n, conservando su diagn?stico y evidencia. |
| 1.6 #123; T2055 | Cierre de candidata por orden: sin mejora, OFF.4461849d integra el encargo; no se presenta como implementaci?n aceptada ni se importa una rama antigua. |
| 3.2a #124; T2081 y selecci?n T2074 que consume | Piloto cerrado sin candidata por orden; resultado publicado2c8e75ad:metadata/t2081/selection.json (0 sitios). No integrado: se descarta para esta entrega, conservando los artefactos; F3/3.2 sigue pendiente. |

Comprobaci?n de pertenencia: `git merge-base --is-ancestor <commit> integration/me1` retorna0 para9c44c637,71145828,0f17de30,5acdfdc9,fea1d058,844e2d30,93ac9ec7,13cfdc03 y4461849d; retorna1 para2c8e75ad. La integraci?n de deltas o recibos no supone incorporar el historial entero de las ramas originales. No se propone cerrar F2 ni F3 ni retirar trabajo pendiente; sus validaciones y entregas siguen por separado.

## T2214: composici?n F3/3.3 por orden810

La paridad nueva de3.2 se incorpora dentro de la regeneraci?n completa3.3. Esta orden sustituye cualquier requisito hist?rico de reproducir el corpus anterior antes de avanzar. [Receta de recepci?n y composici?n](../metadata/tasks/T2214/recipe.json) basada en T2190: inventario de466 miembros, recibos nuevos, soporte dispatch/tablas de la misma generaci?n y objetivos Switch/Thor coherentes. E1 conserva generador y regeneraci?n; E2 prepara recepci?n sin ejecutar variantes. No hay PASS heredado para objetos nuevos. Se mantienen F2/F2a y su prioridad de entrega.


## T2319: evidencia F3 y diagnostico

F3 cf3bddd0 conservado sin recompilar: SHA256 cec8b768e253bff5da1c700c7c459846407f3fab3e630f5ad12def0022234296. Enlace limpio, check_nro, global_gate y QEMU64 dirigido PASS; no equivale a banco integral ni procedencia global. Revision unica e ISA F3 siguen independientes; estos tramites no bloquean FTP.

THOR-2 T2310: 30s estabilizacion y 3x60s; F0 16.1743, F1a 17.6659, F1 19.9952 y F3 21.9478 SubmitFlip/s (F3 SD0.0964, CV0.4392%, +9.7658% frente F1). Son solicitudes SubmitFlip y CPU Thor; no FPS renderizados, ganancia fisica Switch ni atribucion aislada a PF. F0/F1a son contexto historico; F2 no aplica al renderer. Contadores HLE/lookup ausentes son null, no cero. Evidencia y condiciones: metadata/tasks/T2319/thor-comparison.json.

Diagnostico T2301: ISA570278d4 y revision T2306/T2316 8a90fa26 incorporadas; FTP T2312 acredita SIZE182775864 y SHA local3971ae04. Banco parcial: sin productor guest real, consumidor dedicado Switch, HUD/input fisico ni Horizon; no censo completo y limite256 registros de vida. No acredita causa del crash previo ni rendimiento fisico. Recibo exacto: metadata/tasks/T2316/review.json.


## T2324: F3 entregado

F3 subido mediante FTP T2321 a /switch/F3-paridad-ME1.nro; SIZE remoto171446328 y SHA local cec8b768e253bff5da1c700c7c459846407f3fab3e630f5ad12def0022234296. cfg0 descargado: contenido0 con salto de linea, hash verificado localmente; recibo de transporte transfer_only, no validacion funcional. Inventario E4 T2325 incorporado. Recibos: metadata/tasks/T2324/. Sin recompilacion ni cambio del NRO.

3.3 sigue pendiente de validacion fisica Switch; 3.2 permanece incompleto con773583 llamadas. QEMU64 solo acredita extractos dirigidos, no equivalencia integral ni PF/AF exhaustiva. Thor acredita restauracion tipada y banco CPU Linux, no runtime/graficos Switch, FPS renderizados ni ganancia fisica. Procedencia heredada parcial y limites de revision/ISA conservados; no se declara optimizacion aceptada.


## T2338: puertas de variante AF

Candidato T2330/250ab94f: F3-AF-ME1.nro SHA25613f409a83a01e48e33411825eb9066f556dca8ff1acaa027e6b9beda8733da2d conservado. Revision unica T2333/85eeabed e ISA incremental T2334/1ca13833 PASS; recibos integrados sin recompilar. FTP autorizado y no bloqueado por tramite documental; cfg0 y validacion fisica siguen como puertas separadas.

Procedencia parcial:143 fuentes Go/modulo pasaron LF->CRLF en git archive; el hash transformado fue etiquetado incorrectamente como blob raw. Revision acredita solo conversion de finales, sin diferencia semantica adicional. E1 corregira recibos distinguiendo blob LF y fuente compilada CRLF; no igualdad raw ni PASS global de procedencia.

QEMU AF144x128 por modo y64 extractos son bancos dirigidos, no equivalencia integral/exhaustiva. Thor corresponde al ELF AF Linux y solicita SubmitFlip, no FPS ni plataforma Switch; incluye restauracion PF conservadora en salidas mixtas y no acredita ganancia exclusivamente AF ni fisica. Runtime/renderer y dispatch soft TLS F3 conservados por hash. Aceptacion de optimizacion y validacion fisica pendientes. Recibos: metadata/tasks/T2333/review.json y metadata/t2334/verification.json.


## T2340: variante AF entregada

FTP T2337 entrega /switch/F3-AF-ME1.nro: SIZE remoto164868152 y SHA local13f409a83a01e48e33411825eb9066f556dca8ff1acaa027e6b9beda8733da2d comprobados. cfg0 descargado con contenido0 y salto de linea, hash local comprobado; transferencia declarada transfer_only, no validacion funcional. Inventario T2337 integrado en metadata/tasks/T2340/. Sin recompilacion ni cambio del NRO.

3.2 y3.3 permanecen abiertos; entrega AF pendiente fisico, sin aceptacion de optimizacion. Se conservan limites de QEMU dirigido, Thor CPU Linux, PF conservador en salidas mixtas y procedencia parcial. Correccion documental T2339 por E1 pendiente de publicacion:143 fuentes LF->CRLF con hash transformado mal etiquetado; no PASS global de procedencia.


## T2341: erratum de procedencia AF incorporado

T2339/4ed29956 corrige documentalmente el significado de blob_sha256 sin sustituir recibos originales. Verificados por hash los cuatro originales: generator-sources, generation, delivery-manifest y publication. Contrastadas514 entradas contra blobs raw mediante git cat-file:513 transformadas exactamente LF->CRLF, incluida la subpoblacion de143 fuentes Go/modulo; una identidad. No confundir143 con el total transformado. Hash del blob LF y de bytes usados CRLF separados en metadata/tasks/T2341/erratum.json, vinculado por metadata/tasks/T2339/provenance-correction.json.

Sustituye las esperas documentales T2339 anteriores. Procedencia sigue parcial, sin PASS global; sin compilacion, regeneracion ni cambio del NRO AF13f409a8...8733da2d. 3.2 y3.3 siguen abiertos y validacion fisica pendiente.
