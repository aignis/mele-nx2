# Plan nocturno continuo — 1/2 de diciembre de 2026

## Estado reconciliado T1933 — 2-dic-2026

Esta cabecera prevalece sobre el historial inferior, conservado sin reescritura. Foco vigente: correlación física del coste por draw y perfil del hilo principal mediante C sobre 133 exacto.

- Barreras/TSO cerrados por orden del usuario: N01, M01, 141, 142, otras DMB y diamantes TSO. Conservar evidencias; no reabrir esa línea.
- Despacho: sin nuevas subidas hasta disponer del perfil físico o del coste por draw. H01/T1900 pausada; I06/I07 y sus evidencias se conservan, sin nuevas composiciones offline.
- M01/I02 recogidos en `414c709e`; correlación `b991ee75` y explicación `15aa0cb4`. Cámara y parte fija no identificables; los cocientes descriptivos no prueban causalidad ni permiten atribuir deltas entre builds con cámaras distintas.
- C sobre 133 exacto: NRO SHA256 `e0526d1fb541a3c3d8ba5a3e274096586ac8e5f9b351b5f55937eef8bf69796e`. Revisión T1928 e ISA `ae320fd3` aprobadas, con sus alcances diagnósticos; no constituyen PASS global ni prueba física.
- C entregada en `/switch/C-profiler-on133-ME1.nro`: `upload-receipt-C.json` confirma verificación y SIZE remoto 189628472, coincidente con el local. Sin arranque, captura ni persistencia física acreditados por esta entrega.
- `TARDE.md`: máximo tres ejecuciones, 133 primero, mismo guardado y cámara fija; esperar 10 segundos. C manual 100 Hz/45 s; DONE visible no acredita archivo persistido. No se cierra el hito de diez minutos.
- Thor: entrada aislada `a1c09e41` probada; adaptación 133 T1931 en curso. Sin arranque ni perfil acreditados; sus datos CPU no confirman rendimiento físico de Switch ni analizan el renderer.
- Cupo vigente: 15 NRO nocturnos activos. Las cifras y asignaciones inferiores son históricas; 133 permanece como referencia de esta sesión.

## Historial conservado

Actualización de alcance: 1-dic 23:03 UTC, por orden del usuario. Objetivo: mayor rendimiento posible del hilo principal en Normandy con cambios genéricos conservables. La lista inicial no cierra el trabajo. Las 07:00 UTC del 2-dic son un informe, no una parada: seguir iterando hasta que escriba el usuario y actualizar el informe cada hora si hay novedades.

## Bucle y coordinación

1. Elegir de la reserva la mejor relación ganancia posible/riesgo, hilo principal primero.
2. Implementar un único cambio aislado, conservando la referencia.
3. Banco funcional QEMU AArch64, estrés multihilo y ASan/UBSan donde apliquen. Registrar alcance y límites; nunca usar tiempos QEMU como ganancia física.
4. Auditoría adversarial por agente distinto del autor: «¿Cómo hace esto que el juego se cierre o se vea mal en la consola?». Corregir hallazgos o descartar; sin revisiones completas duplicadas. Subsanaciones solo sobre el delta corregido.
5. Empaquetar como peldaño CPU, aislado de medición u opción segura del laboratorio renderer; expediente de arranque, revisión e ISA aprobados sobre los mismos hashes antes de FTP.
6. Actualizar STATUS.md y MANANA.md tras cada entrega, anotar descartes y motivo, volver al paso 1. No esperar consola para trabajo de banco independiente.

Mantener al menos tres agentes con trabajo del bucle mientras el usuario esté ausente. Asignar la siguiente tarea al liberarse un agente; una por ejecutor, sin archivos compartidos concurrentes. E4 no recibe trabajo crítico por fallos de su entorno. No pedir decisiones durante la noche. Atascos sin avance verificable durante más de 30 minutos: aparcar con evidencia y elegir siguiente idea. Dividir trabajos largos en resultados verificables.

Cada dos horas: crítica del plan, supuestos sin evidencia, decisión reciente que cambiaríamos y dato que la refutaría; pedir segunda opinión mediante relevo:auditor y registrar resultado aquí. Primer corte tras esta ampliación: 02-dic 01:03 UTC. Repetir después cada dos horas. El recordatorio operativo de 30 minutos comprueba estos vencimientos; no crear más recordatorios.

## Líneas y estado inmediato

- E1, CPU/runtime: terminar ISA reutilizable de 139/140 y ligarla a enlaces corregidos; después 142 y siguientes candidatas CPU. No retirar barreras PF/AF sin propiedad acreditada.
- E2, integration/me1: corregir wrappers de 139/140 y nuevas puertas de arranque; composición y expediente por NRO, después menú del laboratorio cuando E3 publique su interfaz. No recompilar ni reenlazar lo que siga válido.
- E3, video_core: acreditar primero fuentes/cabeceras/flags de las TU efectivas contra el archivo enlazado del 133, recompilando sin cambios solo las TU objetivo. Priorizar después T351 por rangos cambiados como primera opción segura del laboratorio; scan a continuación. Diagnósticos aplazados hasta acreditar procedencia, transiciones y ahorro. Todas las opciones OFF al arrancar, interfaz publicada antes de consumo por E2.
- Investigador: adversarial y subsanaciones independientes, reserva CPU/runtime y fuentes existentes. Máximo 20 comandos agrupados por análisis. Sin implementación.
- 139/140 actuales rechazados: faltan wrappers nvIoctl, nvIoctl2 y pthread_create del 133. Las 554 LOAD y entradas conservadas no prueban consumidores idénticos. Conservar evidencia rechazada; restaurar opciones completas del enlace y verificar llamadas efectivas antes de nuevos hashes.
- 141: T1734, d2b9ee12, acredita 64.910 sitios PF/AF, pero reproduce alias de contexto principal/raw en banco. No prueba una carrera del juego. Conservar todas las barreras; idea aparcada hasta nueva evidencia de propiedad o una corrección aislada con sus puertas.
- 142: out/barriers133/inputs142-t1732.json, productor ff6cb04e y entradas 464 T1214 + sustituciones 126/127. Conservar fallback y atomics. Exigir 113 QEMU + 22 litmus; subconjunto exacto si no cabe corpus completo. No tratar RBP/TLS como prueba de privacidad.

## Entregas sobre el 133 exacto

A. Escalera CPU: N01 = 139; cada peldaño siguiente conserva el anterior y añade exactamente un cambio. N02 solo si acredita su delta; no saltarse puertas para rellenar números. La incorporación de contexto privado sigue condicionada a la prueba fallida de T1734. Una candidata medida no pasa a producción segura por estar en la escalera. Conservar recibo del padre y delta, comparando también contra 133.

B. Aislados «solo medición»: 140 y experimentos que solo cuantifican un coste, siempre separados de la escalera. 139/140/141 no requieren estimación defendible para subir tras pasar puertas; el umbral del 5 % sigue para renderer y otros extras, salvo nueva orden. No inventar estimaciones a partir de recuentos estáticos o tiempos agregados.

C. Un único laboratorio renderer: base 133, mejoras acumuladas como opciones independientes ON/OFF en el menú existente ZL+ZR+Minus; todas OFF al arrancar, referencia restaurable. Solo cambios seguros entre frames; opciones que necesitan reinicio o cambian contratos de recursos quedan fuera. Sin UI de arranque nueva. Overlay en vivo: ms/frame, ms hilo principal, ms renderer, MiB flush, scan y subida, reutilizando contadores y distinguiendo medidas no disponibles. Registrar opciones por run. E3: renderer y API sin constructores/TLS nuevos; E2: overlay existente. No editar los mismos archivos a la vez. Comprobar equivalencia funcional con opciones OFF y transiciones ON/OFF.

Máximo 10 NRO nuevos en SD: escalera, aislados y un laboratorio. Si se supera, retirar del lote peldaños intermedios menos informativos; sin borrar nada del PC. NRO SD deprecados se mueven a /switch/old/ mediante tools/sw2_ftp, nunca se borran. Actualizar MANANA con el lote real y hashes, no confundir preparado con subido. 133 permanece como referencia. C de profiler solo podría ser aislado adicional si cumple todas las puertas y sin desplazar mejoras; su base divergente no se rebasa silenciosamente.

## Expediente obligatorio de arranque por NRO

Publicar startup-dossier.json junto a verification.json, ligado al NRO/ELF final y al 133. Si una comprobación falla o no se acredita, no subir y continuar con otra idea.

- 554 LOAD en el mismo orden y con repeticiones; heredar idénticas opciones funcionales de enlace y consumidores efectivos, incluidos los tres wrappers perdidos.
- Mismas entradas .init_array y mismos constructores estáticos; ningún código nuevo antes del menú principal. Mostrar comparación cruda y resolución de símbolos, sin ocultar diferencias.
- Mismo tamaño/disposición de TLS, mismos hilos de arranque y tamaños de pila. No inferir identidad de consumidores solo por hash de bibliotecas.
- Diferencias de instrucciones exclusivamente en posiciones declaradas. Identificar también cualquier efecto de relocación/enlace; ninguna diferencia ajena sin declarar ni ninguna exención implícita.
- Añadir diff de Discarded input sections, tabla símbolo -> proveedor efectivo para weak/wrap, y prueba de llamadas reales; ningún weak funcional debe resolverse accidentalmente a lift_videocore_stubs.o. Comparar PT_LOAD/PT_TLS/DT_RELR/e_entry/.fini_array, cabecera OUN0 y tamaños NRO; documentar diferencias declaradas sin ocultar fallos. Recibo exacto elf_raw -> elf_final del parche post-enlace patch_replay_libgcc.py, con offsets y hashes.
- Laboratorio OFF: camino ejecutado del 133; acreditar forwarding Vulkan, recuperación, sincronización y ausencia de trabajo opcional, además del estado OFF registrado.
- Una línea de riesgo residual y motivo; QEMU en x86-64 no reproduce orden débil ARM ni acredita arranque/estabilidad física en Horizon.

Además: banco aplicable, enlace limpio desde integration/me1, check_nro, revisión única/adversarial e ISA en paralelo desde enlace/check_nro. Tras corregir enlace sin cambiar objetos, reutilizar auditoría de objetos y revisar el delta final y sus consumidores; ligar conclusiones al hash nuevo, nunca heredar un PASS de otro binario sin comparación.

## Reserva ordenada — reponer antes de bajar de cinco

Prioridad CPU/runtime; elegir una por implementación, no ensayar hipótesis concurrentes sobre los mismos archivos.

1. 139 corregido, 141 con propiedad acreditada, 142 conservador desde fuentes. No repetir T1734 sin nueva evidencia o cambio de contrato.
2. Clasificar las 126.319 «otras» barreras, comprobando el denominador contra inventario efectivo.
3. Acreditar más sitios RBP mediante flujo y escapes; verificar las 28.260 del planteamiento contra las clases reales.
4. Entender condición y frecuencia dinámica de los diamantes TSO; separar alineación natural, cruce 16 B y ruta lenta.
5. Cuatro DMB/tres LDAR del despacho indirecto: contrato de publicación, cuotas y costes; no quitar sincronización sin prueba.
6. Flags no leídos: eliminación conservadora con equivalencia y regresiones.
7. Hipótesis de giro del heap refutada para priorización: g_heap_lock usa LiftMutex/mutexLock bloqueante. Normandy seq=84: 5007 ms principal, 4 ms spin, 51 ms sleep. No construir candidata de spin-heap. Cualquier futura contención exige evidencia propia; priorizar indirecto/HLE/flags activos.
8. Semáforos de condición única/despertar general; preservar semántica y progreso.
9. Despacho HLE por cadenas y lock común; recuperar HLE indexado y tabla de despacho ya validados en noviembre, contrastando aplicabilidad al 133 antes de reconstruir.
10. Otros hilos: atribuir los 3–4 s CPU por ventana de 5 s; no confundir acumulado multihilo con tiempo del principal.
11. Renderer: flush T351 por rangos cambiados; corrección de conjunto escaneado; identidad real de resubidas 18–40 MiB/frame y detección de contenido sin cambios.
12. Renderer: diagnósticos Blackbox116/VA1354, presupuesto/expulsiones y orden de invalidación de descargas.

Fuentes: out/133-performance-verification/metrics.json, registros físicos del 133, ELF y recibos del 133, docs/reviews, auditorías y antecedentes Relevo. Perfil 2,57 % = Thor/Android referencia 84, mock/silent; solo correlación histórica (profile-crosscheck.json), no perfil Switch 2 ni ganancia acreditada. 138 cancelado por staging_hit/upload_ns cero; no repetir sin evidencia nueva. T837/B1 solo antecedentes limitados. No identificar imágenes persistentes solo por dirección agregada.

## Thor, permisos y disco

Probar ADB existente sin pedir intervención, sin instalación ni configuración del sistema. Si accesible, usar para estrés ARM real con identidad y configuración congeladas, banco serializado, calibración AA del protocolo out/t976/PROTOCOL.txt y protocol.json cuando aplique. Si no responde, registrar y seguir; no bloquear entregas elegibles. No cambiar relojes.

Sin borrados, push forzado, instalaciones, reloj, driver ni código nuevo de arranque. CPU 998 MHz de fábrica. No modificar dc civac/dc cvac. Antes de compilar: 40 GB libres, nuevas salidas/objetos/temporales fuera de /home, binarios fuera de Git. Conservar entradas, bibliotecas y temporales de recibos. Fuentes históricas /home solo lectura, acceso Linux por wsl -d Ubuntu --, nunca wsl.localhost. Push y ls-remote según reglas Git/disk para cambios de código; investigador sin implementación.

FTP únicamente tools/sw2_ftp, 192.168.1.36:5000, alternativa 1337; una conexión por lote, operación serial y al menos 1 s entre operaciones, máximo dos reintentos separados por 5 s. SIZE remoto para subidas. No recoger/archivar un run antes de confirmar que terminó. No pedir pruebas nocturnas al usuario.

## Persistencia, informe y recordatorios

PLAN.md: rumbo y crítica cada dos horas. STATUS.md: resultados, evidencia, descartes/motivos, tareas, siguiente acción y cupo real. MANANA.md: único fichero de instrucciones al usuario, siempre al día tras cada entrega.

MANANA: ruta corta de hasta cuatro ejecuciones empezando por 133, nombres exactos SD verificados, contenido, botones, espera, qué observar y comunicar; solo carga, aspecto y cifras del overlay. Cifras detalladas las recoge el equipo por FTP. Árbol de decisión con candidatos reales, opciones/orden del laboratorio y métrica esperada; ruta larga opcional. No pedir fotos ni cálculos manuales.

A las 07:00 UTC publicar informe con tabla y enlace a MANANA, seguir iterando sin consola y actualizar el informe cada hora si hay novedades. No declarar objetivo completo ni detener agentes por terminar una lista. Solo tres recordatorios: disco (#1), informe (#3) y operativo cada 30 minutos (sustituto de #7). El operativo incorpora mínimo tres agentes, crítica cada dos horas y actualizaciones horarias después del informe; no crear recordatorios extra.

## Crítica al ampliar el plan — 1-dic 23:03 UTC

Supuestos corregidos: 554 LOAD no garantizan wraps ni consumidores; TLS/RBP no demuestran privacidad; perfil Thor no es Switch; eliminar toda la actividad del renderer no estima ahorro diagnóstico. Cambiaríamos cualquier entrega autorizada solo por hashes de entradas: ahora exige expediente de consumidores/arranque y equivalencia OFF. Falsaría una mejora funcional cualquier mutante no detectado, carrera/orden adverso, cambio de inicialización/TLS o wrapper perdido; ganancia solo física y comparable. Pendiente segunda opinión del Auditor sobre suficiencia y coste de estas puertas y sobre el siguiente cambio CPU frente al laboratorio; sin frenar la subsanación esencial.
## Segunda opinión incorporada — 1-dic, tras 23:08 UTC

Auditor contrastado: LiftMutex del heap llama mutexLock en lift_sync.h:112; telemetría game133, run 7a7e4fd6, línea 5473/seq84: cpu_main_ms=5007, game_cpu_ms=5004, spin_wait_ms=4, sleep_wait_ms=51. Esto refuta priorizar spin-heap, no demuestra ausencia universal de contención ni ausencia de otros spins. Próximo estudio CPU: indirecto/HLE indexado/flags, reutilizando noviembre.

La receta T1738 ya advertía fuentes divergentes y Guard1357 dependiente de VA1354::Guest. No basta convertir una guarda de compilación a un toggle: antes de implementar cada opción, baseline de TU efectiva sin cambios y diferencial de forwarding, decisiones de guardia y transiciones OFF->ON->OFF, recursos vivos y concurrencia. Mantener inventario/guardia funcionales; diagnósticos no elegibles sin esa prueba. E3 entrega primero procedencia reutilizable y pasa a T351; no rehacer todas las bibliotecas.

El crash OFF de 135 sigue sin causa acreditada. El laboratorio no hereda sus fuentes ni deltas sin justificar su equivalencia con 133. Una coincidencia de receta histórica no basta para atribuir ni descartar el fallo; cualquier camino compartido cambiado requiere comparación adversarial antes de entrega. No convertir una investigación indeterminada en permiso para saltar puertas.

Supuesto que cambiaríamos: que menor flush equivale por sí solo a más del 5 % global. Sus 3,57–4,79 ms/frame no lo acreditan; efectos indirectos sobre caché/CPU son hipótesis, no ganancia medida. Prueba refutadora de T351: cualquier byte modificado que no llegue al consumidor GPU, error de sincronización, mutante no detectado o transición que cambie recursos/guardia. También medir coste de detectar cambios para evitar más trabajo que el ahorrado. Nueva crítica completa sigue prevista a 01:03 UTC.

Reserva HLE actualizada tras T1748: out/night-20261201/cpu-active-recipe.json identifica T1173 y fuentes efectivas 133, pero T1178 conserva 12 MISMATCH y no acredita equivalencia. Es una propuesta condicionada, no candidata validada ni mejora seleccionada. No portar ni repetir el banco completo sin diagnosticar diferencias y justificar nueva evidencia. Eliminar costes por resolucion conservando contratos modernos puede constituir un cambio nuevo, aislado y validable; no trasladar cuerpos completos del 84.


Corte T1747: 142 queda conservado como parche/subconjunto, no elegido para composicion de rendimiento. Anade 1284 sitios DMB en la funcion regenerada; esto no mide coste dinamico ni demuestra regresion, pero tampoco acredita ahorro. Compatibilidad con N01 no resuelta, ASan no acreditado y revision externa pendiente. Siguiente paso CPU: diagnostico acotado de los 12 MISMATCH historicos de HLE antes de portar; no repetir la serie completa ni asumir equivalencia por un banco parcial.


Resultado T1756: el seguimiento actual no acredita omision segura T351. Implementacion conservadora devuelve todos los rangos, ahorro cero; no se compone ni sube esa opcion. Reabrir reduccion de flush solo con nueva prueba de escritores/alias/lifetime. Con procedencia T1749 ya acreditada, siguiente implementacion renderer: Blackbox116 de captura/registro como opcion segura, manteniendo VA1354 y Guard1357 funcionales, sin llevar bookkeeping T351 inutil al candidato. Mantener inicializacion y recuperacion originales; medir coste sin inventar ganancia global. Detector de cambios sigue en investigacion para siguiente ciclo.


Siguiente ciclo CPU tras ISA N02: experimento nuevo de resolucion HLE indexada en fuentes efectivas133. Nueva evidenciaT1753: los doce MISMATCH comparaban DCB distintos y cuatro eran AA, por lo que no atribuyen causalmente el desacuerdo al selector; sigue sin conocerse su causa previa. Esto no aprueba la candidata antigua. Reutilizar T1173 solo como mecanismo/generador, conservando cuerpos/proveedores/locks/activation133 y validando contratos pareados con igual preestado/argumentos/efectos. Baseline reproducible, fallback exacto, tabla constante sin inicializadores/TLS nuevos; si no se puede aislar y probar, aparcar sin NRO.


Resultado T1767: receta local de 14 pares INC/DEC->sobrescritura completa en _fn_0x7b330, con 28 instrucciones menos previstas. Es una unidad de correccion propuesta, no una ganancia fisica ni una reactivacion de liveness global (T1511 mantiene SkipFlags/CarryDead/OverflowDead generales a false). Ampliar inventario y buscar funciones relevantes con baseline reproducible antes de seleccionar nuevo peldano; preservar observaciones, excepciones, callbacks, PF/AF y cambios de alineacion fuera del delta.

## Critica del corte 02-dic01:03UTC (iniciada01:02UTC)
La procedencia y el OFF estatico de L01 ya superan revision/ISA, incluida la subsanacion TLS; no acreditan el 5% ni estabilidad fisica. No dedicar otra ronda de revision o instrumentacion al laboratorio sin candidata elegible. T351 sigue con ahorro cero y scanner bloqueado por eventos GPU incompletos; audio no acredita contencion del principal. Estas tres vias no justifican nuevas implementaciones ahora.
Supuesto mas fragil: abaratar despacho equivale a reducir sustancialmente los200ms/frame. Los bancos1b prueban equivalencia y coste local, no frecuencia fisica ni cuello de botella. Refutaria su utilidad una comparacion N02/N03 sin mejora reproducible; no usar su indice1MiB ni menos instrucciones como promesa deFPS. Siguiente entrega concreta: N03=N02+hash1b, paquete y preflight listos; enlaceE2 y puertas finales pendientes. HLE bloqueado por permiso, no esperar ni duplicar ese trabajo. Piloto flags restringido a14pares y reproduccionOFF; aparcar si no conservaN01.
Cambiaríamos el reparto si la preparación de extras desplaza el enlace de una candidata lista. Solicitud de segunda opinion al Auditor: priorizacion del enlaceN03 frente al piloto, suficiencia de evidencia1b y mejor siguiente delta CPU. No reabrir renderer/audio sin resolver sus bloqueos.
Reserva superior a cinco: ruta rapida indirecta sobre indice inmutable (investigar contratos antes de implementar), piloto flags, HLE indexado bloqueado, contexto exclusivo bloqueado, scanner por versiones bloqueado por productoresGPU, Audio3d condicionado a evidencia principal, nuevas clasesDMB con prueba de propiedad. Ideas bloqueadas no se tratan como candidatas listas. Siguiente critica prevista03:03UTC; informe07:00UTC y continuar.

Segunda opinion del corte01:03, recibida01:06UTC: E2 está cerrando el piloto, no atascado; conservar recibo sin NRO y pasar inmediatamente a N03, tope01:14UTC si no informa antes. El 4x local de lookup no implica FPS: 1b solo beneficia miss lento tras SAVE608B y añade1MiBRO/doble indirección con coste de localidad desconocido. Auditoría final debe resolver75.320relocaciones y patch_replay_libgcc con offsets nuevos, sin heredar offsetsN02. FastpathT1788 sigue en investigación; cualquier mejora de cuotas/LDAR será otro delta con contrato específico, no autorización implícita de retirada.
Aceptada necesidad de control independiente de N01: preparar133 exacto más objeto1a+1b ya probado, declarando ambos cambios de despacho, sin retiradaDMB ni esperarT1788. ConservarN03 y medir también contra133; no atribuir individualmente ganancia de dos cambios en el control. Máximo10NRO sigue vigente. STATUS inmediato reconciliado; siguiente crítica03:03UTC.

Actualizacion T1791 (01:15UTC): indirect-quota-lifecycle.json acredita estaticamente principal nativo con cuota configurada (default4096; entornoME1_YIELD_QUOTA fisico no acreditado), workersUINT_MAX y cuota=1 persistente tras tick preemptive hasta reinicializacion explicita. Por tanto no asumir ni recarga periodica4096 ni que el lookup lento sea raro durante Normandy; frecuencia fisica sigue desconocida. Siguiente correccion candidata: consumo/comprobacion de cuota indirecta en preemptive, aislada y con ruta cooperativa/diagnostico preservados. No mezclarla con N03/I01 ni bloquear sus puertas. Piloto inmutableT1792 conservado antes de receta final; caso fn nula aun pendiente. T1787 tiene prioridad.

Control#8,02-dic01:38UTC: tres lineas comprobadas por tablero/artefactos recientes, sin atasco30min. SD5/10 y MANANA actual reconciliados en STATUS inmediato. Reserva CPU repuesta: correccion cuota (en cierre), fastpath de rechazos (caso nulo pendiente), memcmp exclusivo (receta lista), cache compacta atomica64 (investigacion), piloto flags14pares (conservado sin NRO), strlen/wcslen existentes como futuros contratos separados (requieren receta/ABI propia; no habilitar tier2 global). HLE indexado bloqueado por permiso permanece fuera de la capacidad activa. Ideas renderer/audio bloqueadas no se tratan como implementaciones listas. Prioridad al siguiente paquete cuota, sin esperar fastpath/HLE; no nueva critica antes03:03UTC salvo evidencia que cambie el rumbo.

Control#8,02:09UTC: PLAN/STATUS/MANANA leidos, situacion inmediata actualizada. I02 entregado6/10; I03 aprobado esperando reciboFTP, no contabilizarlo aun. Tres lineas asignadas (FTP, memcmp, reserva strlen), sin atasco30min; no duplicar tareas pendientes por snapshots antiguos. Reserva a desarrollar antes de implementacion: memcmp exclusivo activo; strlen; wcslen; threadid; timecounter (todos contratos tier2 existentes, requieren selector/banco propio, no activacion global); cache atomica32+32 con modelo/estres pendientes. Flags14pares conservados, sin prioridad de NRO segun Auditor. No nuevas supuestas ganancias desde frecuencia estatica o defaults; siguiente critica03:03UTC.

Control#8,02:38UTC: tres líneas asignadas (composiciónI04, ISA y alcance formalpacked), sin atasco30min; reservar7/10hasta reciboI04. Reconciliados STATUS y MANANA canónicos con recibos verificados: la copia leída aún omitíaI03 pese al informe de entrega. Próximas tareas deben usar rutas absolutas V:/masseffect/me1-sw2/out/night-20261201/{STATUS,MANANA}.md y comprobar contenido final, sin confiar en copias de otros worktrees. Reserva de cinco vías:strlen,wcslen,threadid,timecounter exclusivos y cachépacked sujeta a prueba; todos con bloqueos explícitos, no activación global. Próxima crítica03:03UTC;07:00informe y seguir.

## Crítica del corte03:03UTC — registrada03:07UTC
I02/I03/I04 cierran corrección de cuota, sondeo inmutable y memcmp exclusivo con puertas estáticas; I04 ya subido, cupo8/10. No hay prueba física ni ganancia acreditada. Mayor supuesto pendiente: que los contratos HLE elegidos consuman una parte relevante del frame; los32 archivos133 no registran configuración/hits/cuota, y conteos sintéticos no la sustituyen. No convertir nuevos selectores en promesas deFPS.
Cambiaríamos la prioridad si seguir habilitando contratos pequeños desplaza una reducción amplia del coste de despacho. Packed32+32 tiene resultados hardware64 útiles; C11-64 no está acreditado, y publicación/memoria/lifetime siguen condicionados. Hace falta decidir el alcance suficiente para un prototipo ASM, sin pedir prueba imposible de ausencia de toda corrupción ajena ni ignorar escritores reales. Se consulta al Auditor antes de implementar ese protocolo; no repetir revisión de NRO.
Dato refutador: cualquier acceso partido/no atómico al nuevo almacén, publicación tardía, mutación/rebinding de destinos o fallo de preservación de ABI/gates/cuota impide entregar packed. También bloquear si la plataforma no garantiza memoria Normal coherente para ese BSS. Se mantienen los requisitos de candidato final y los límites físicos; ningún PASS C11 inventado.
Reserva:strlen en implementación; wcslen,threadid,timecounter con recetas individuales; packed condicionado; NZCV AArch64 en investigación. Dos plazasSD restantes: preparar siguientes candidatos offline y elegir por evidencia, sin superar10ni detener la noche. Próxima crítica05:03UTC; informe07:00UTC y continuar.

Control periódico 2-dic, posterior a T1847: I05 ya reúne revisión, arranque e ISA, permanece offline. I06 compuesto sobre I02 (NRO036d90b1), enlace/check_nro PASS; E2 acota puertas de arranque y memoria, sin autorización FTP. SD sigue8/10 hasta nuevo recibo; una plaza reservada para packed, última pendiente. E1, E3 e Investigador detenidos por permisos exclusivos del usuario: no cuentan como agentes activos; no duplicar sus implementaciones ni eludir permisos. E4 recibe preflight FTP no crítico. Próxima crítica05:03UTC, no vencida en este corte; Auditor ya delimitó las puertas estáticas PARTIAL_DIAGNOSTIC.
Reserva conservada: packed como prioridad activa; NZCV (370 ventanas locales, sin activación); HLE indexado bloqueado por permiso; strlen preparado offline; wcslen/threadid/timecounter aparcados hasta frecuencia física. No convertir la reserva en nuevos selectores ni en estimaciones de FPS. Threadid STOPPED_PARTIAL_NO_PASS. El mínimo de tres agentes activos no se cumple por los bloqueos; se registra sin presentar tareas bloqueadas como actividad.

Control periódico tras T1861: SD9/10 por I05 (da7d1dd7, SIZE190664760); MANANA publicado y corregido4dd558da. I06 tiene prepublicación acreditada e ISA f43d9c31; falta revisión única por permiso del Investigador, no FTP. NZCV conserva un banco aislado PASS997de8e7 y análisis924f685b: continuación guest equivalente, posible diferencia en volcado PSTATE.C29; sin activación ni NRO por un sitio. Siguiente investigación encargada a E2: reducir prólogo del hit indirecto manteniendo ABI y guardas, sin duplicar HLE de E1. Reserva de cinco o más líneas conservada, con bloqueos diferenciados de candidatas listas; no reactivar selectores sin frecuencia física. E1/E3/Investigador siguen detenidos por permisos. Próxima crítica05:03UTC; informe07:00UTC y seguir.

Control periódico tras T1866: prólogo aislado validado28d0dd4e y compuesto offline como I07 (d356decc,NROe8fd78e3,ELF731fe5ce); enlace/check_nro y hashes comprobados. ISA T1867 en curso, revisión única bloqueada por permiso; no consume plaza SD ni retrasa I06. SD9/10 y MANANA vigentes; disco completo verificado04:09/04:11UTC, VHDX228076814336bytes. E4 retoma corte no crítico de controles SD ya recogidos. Reserva: packed pendiente de revisión; prólogo I07 pendiente de puertas; NZCV aislado conservado; HLE indexado bloqueado; wcslen/threadid/timecounter aparcados. Ninguna de las vías bloqueadas se presenta como candidata elegible ni nueva implementación activa. Próxima crítica05:03UTC; tres permisos impiden el mínimo de tres agentes activos, sin eludirlos.

## Crítica del corte05:03UTC — iniciada tras T1870
SD9/10, I06 conserva la última plaza, pendiente de revisión única. I07 tiene enlace/check_nro e ISA570be575, permanece offline pendiente del mismo revisor. Dos vías SoA tiene objeto experimental y bancos fea7b7fb: primario13 instrucciones como I07, secundario21; coste y distribución físicos desconocidos. La igualdad del conteo primario no acredita igualdad de latencia ni mejora global: reducir conjuntos a2048 puede aumentar conflictos y cada miss publica más. Ejemplos sintéticos ya mejoran y empeoran; no seleccionar I08 para SD por esos resultados. Se autoriza solo su composición offline, sin modificar I06/I07.
Supuesto más frágil: que el coste dominante sea la caché indirecta y no cuerpo guest/HLE. No existen secuencia física ordenada acreditada ni hit/miss que permitan extrapolar; no convertir 75320 vectores de corrección en perfil de trabajo. Refutaría la candidata cualquier tupla inválida aceptada, nueva dependencia de publicación/lifetime, ABI rota o regresión reproducible frente a su padre. Para rendimiento, una distribución física sin misses suficientes puede descartar dos vías aun con corrección perfecta.
Se pide segunda opinión al Auditor sobre el límite de candidatas offline pendientes de revisión y la siguiente línea de mayor valor mientras E1/E3/Investigador están detenidos por permisos. E4 no recibe trabajo crítico, no se eluden permisos y no se pide intervención nocturna. Prioridad de entrega sigue I06 al quedar elegible; I07/I08 no lo retrasan. Reserva: packed/revisión; prólogo I07; dos vías; NZCV conservado; HLE indexado bloqueado; selectores wcslen/threadid/timecounter aparcados hasta frecuencia física. Próxima crítica07:03UTC; informe07:00UTC y continuar.

Auditoría del corte05:03 aceptada: detener más composiciones offline, incluido I08 antes del enlace si no comenzó; si está enlazando, conservar resultado sin relanzar ni iniciar ISA. No ampliar la cadena de caché sin frecuencia física. Siguiente línea E2: contrato de lectores/escritores de los dos LDAR de CACHE_FAST, sin implementación ni NRO hasta resolver publicación. Después diversificar a semáforos globales o barreras no clasificadas, una línea cada vez. Actualizada Situación inmediata y corregidos seis caracteres dañados de MANANA; destacar en informe07:00 los tres permisos que bloquean la revisión de I06.

Control periódico tras T1872: I08 ya había pasado enlace/check_nro al interrumpir; corte ea7eedd7 y NROa42e99e4 conservados, sin validación final ni ISA. T1871 pausada y sin nuevas composiciones. T1874 en curso sobre contrato LDAR, sin atasco nuevo; tres permisos mantienen incumplido el mínimo de tres agentes activos. Reserva repuesta: LDAR, semáforos globales, DMB otras, diamantes TSO y HLE indexado bloqueado; no hipótesis paralelas ni selectores sin frecuencia. SD9/10, instrucciones vigentes, I06 pendiente de revisión única. Crítica05:03 ya hecha; próxima07:03UTC, informe07:00UTC y seguir.

Control periódico tras T1876: LDAR conservados por contrato no cerrado (e5090fe5); semáforos confirmados (bdb2c3a3) y banco aislado de condiciones por objeto validado en host (a0282da4), sin producción ni ganancia física. T1877 recién iniciado clasifica DMB otras, sin atasco30min; no se interrumpe ni se abre otra hipótesis. Reserva de cinco vías: DMB otras, diamantes TSO, portabilidad de condiciones estables, partición de mutex/registro condicionada y HLE indexado bloqueado. SD9/10, I06/I07 pendientes de revisión por permisos, I08 pausado. Disco05:32UTC ampliamente por encima40GiB; VHDX228479467520bytes. E4 solo publicación no crítica. Mínimo de tres activos impedido por los tres permisos; próxima crítica07:03UTC e informe07:00UTC, sin parada del bucle.

Control periódico tras T1880: DMB otras clasificadas7108fa99, sin retirada certificada; diamantes TSO caracterizados87c1114a: predicado por dirección/tamaño, no modo global. Modelo de caída directa1e8feef5 conserva todas las primitivas, sin salto extra rápido; faltan sitios/CFG/fallos reales. T1881 recién iniciado construye banco AArch64 aislado, sin atasco30min ni nueva hipótesis paralela. No NRO ni objeto Switch, SD9/10 y composiciones detenidas. Reserva: banco/CFG TSO, portabilidad semáforos, partición condicionada, propiedad de contexto y HLE bloqueado, con límites explícitos. E4 publica solo documentos; tres permisos impiden el mínimo de tres agentes activos. Informe07:00UTC y crítica07:03UTC, continuar después.
