# Seguimiento de multicore y GC - 24-11-2026

Este documento sigue los puntos de la revision `docs/reviews/20261124-multicore-gc-review.md` de la raiz compartida y los resultados comprobados posteriores indicados abajo. Esa revision es una fuente local y no forma parte de `integration/me1` en este corte. El estado general y sus seis niveles siguen en [estado actual](estado-actual.md); este documento no sustituye esa fuente. Los estados indicados se refieren a cada cambio concreto, no a la existencia de un diagnostico, banco o propuesta relacionada.

Niveles: 1 implementado; 2 pruebas de componente superadas; 3 revision aceptada; 4 integrado y construido; 5 desplegado; 6 validado en consola. **Propuesto, sin nivel 1** significa que el cambio descrito aun no se ha implementado o no hay prueba de ello. Una prueba fallida o un banco bloqueado no alcanza el nivel 2. Los estados de ramas experimentales no implican integracion en el candidato oficial.

## Contexto y evidencia posterior

- En el log `out/console/crash-20261124-08-extra/t8-upstream.log`, verificado con SHA-256 `1fe5e458e5368efb9d5afa4dc9455c33677ac158a6e42e95277f6714797ebc18`, el fallo terminal de 08 a las 11:29:39.524 es `ErrorOutOfDeviceMemory` en `buffer.cpp:89`, hilo `GpuCommandProcessor` (#563). La firma coincide con 06; el log no indica tamano, uso ni estado del allocator, por lo que no demuestra una causa concreta por peticion.
- `VK_EXT_memory_budget` no esta disponible en NVK de 08 y VMA se crea sin esa extension: sus cifras fallback de budget/usage no describen el presupuesto real del sistema (#564). La telemetria OOM se interpreta como indicio, no como clasificacion causal (#565).
- `513567a1` implementa un diagnostico OOM y `288fcc6d` documenta la composicion de biblioteca y la puerta host. Estan condicionados a revision y cierre de correlacion inequivoca build/run, procedencia fijada y persistencia del volcado antes del assert, sin handlers de excepcion (#572). No hay NRO nuevo ni validacion en consola. La puerta QEMU de esa composicion no ejecuta el renderer Switch ni el backend de audio Switch. Detalle: [diagnostico](https://github.com/aignis/mele-nx2/tree/513567a10bc36a10954e9a24e1750cf39105bba3/docs/reports/oom-buffer-diag-20261124), [composicion](https://github.com/aignis/mele-nx2/tree/288fcc6df4030f21bfcce654c20f839ff48b5b65/docs/reports/audio-oom-composition-20261124).
- Los 576.897.024 bytes/flip son entradas acumuladas a hashes de `DirtyScanner`, no trafico GPU ni tiempo medido. Con la ventana diagnostica activa no se atribuyen FPS a esa etapa; se requieren tiempos y A/B equivalente (#566).
- El banco GC sin ASan fallo antes del callback en `Shader::Info::RefreshFlatBuf`: codigo antiguo leyo `flattened_bufsize` en `+0xca0` como cero; el layout vivo lo situa en `+0xcb8` con valor 16 y la copia fue a destino nulo. `ElfInfo` conservo direccion y contenido (#567, #570, #571). El corte `PROVENANCE.md` de las 12:00 conserva el inventario. La reconstruccion debe cerrar consumidores de cabeceras/layouts y fuentes overlay y verificar codigo enlazado (#568, #570); este defecto del banco no demuestra ni refuta los riesgos de GC.

## Multicore y concurrencia

### B1 - Orden TSO de accesos traducidos

- **Tipo:** correccion. **Estado:** propuesto, sin nivel 1 para el cambio de clasificacion y su validacion multicore.
- **Problema y ubicacion:** la heuristica que trata `[RBP+x]` como pila puede dejar sin orden accesos donde RBP es puntero de datos; generador y `tools/rewrite_acquire_release.py`, con ejemplos y recuentos de `out/lift-elf` en la revision.
- **Dependencias:** identificar el corpus real de la composicion; precede a 2C-1 junto con B2-B4.
- **Cambio minimo:** considerar RBP pila solo si el prologo establece `MOV RBP,RSP` y la funcion no lo reasigna; tratar el resto con el orden TSO requerido.
- **Aceptacion:** auditor de corpus con cero sitios RBP no-frame sin orden y litmus publicacion datos/flag en Switch 2, sin resultados incoherentes en al menos 10^9 iteraciones.
- **Evidencia:** auditoria estatica de la revision; no se ha probado que `out/lift-elf` sea el corpus de 466 objetos de la composicion nativa.
- **Riesgos/limites:** QEMU sobre x86 no demuestra orden ARM debil; considerar vectoriales, cadenas y accesos que cruzan 16 bytes.

### B2 - Coherencia de la cache de despacho indirecto

- **Tipo:** correccion para ejecucion guest realmente paralela. **Estado:** cache integrada y probada para la configuracion aceptada de un nucleo; la garantia para 2C-1 no alcanza nivel 1 de este punto.
- **Problema y ubicacion:** `runtime/bare/dispatch_guest.S`, tabla `recomp_indirect_cache`, carga/almacenamiento del par RIP/destino; un par incoherente podria saltar al destino equivocado.
- **Dependencias:** confirmar atomicidad y semantica aplicables en hardware o elegir un protocolo que no dependa de ellas; prerequisito de 2C-1.
- **Cambio minimo:** cache por hilo en TLS o protocolo de publicacion/validacion coherente, si la atomicidad requerida no se demuestra para el uso concreto.
- **Aceptacion:** escritores con claves que colisionan y lectores concurrentes en Switch 2, sin pares incoherentes en al menos 10^9 lecturas; verificar ademas la semantica del protocolo elegido.
- **Evidencia:** cache aceptada en 05 (#524) y composicion 1C aceptada (#534, #538); la revision original no acredita la coherencia del par en ejecucion guest multicore.
- **Riesgos/limites:** el pase 1C y QEMU no equivalen a prueba 2C de orden y atomicidad; TLS cuesta memoria por hilo y un seqlock necesita demostrar sus carreras.

### B3 - Publicacion de etiquetas GPU

- **Tipo:** correccion. **Estado:** propuesto, sin nivel 1 para el cambio descrito.
- **Problema y ubicacion:** `runtime/bare/gnm/gnm_driver.c`, `put_label` para EOP/RELEASE_MEM y bucle WRITE_DATA, emplean stores planos; una etiqueta de 64 bits puede partirse o publicarse sin release.
- **Dependencias:** protocolo de memoria guest de B1; prerequisito de 2C-1.
- **Cambio minimo:** stores atomicos release del ancho pertinente para etiquetas y release al menos en el ultimo dword de WRITE_DATA, tras verificar alineacion y semantica.
- **Aceptacion:** prueba en hardware de etiqueta de 64 bits sin valores partidos y litmus datos antes de etiqueta frente a lector acquire.
- **Evidencia:** inspeccion estatica de la revision, contrastada con el acquire de `lift_pm4_queue.c`.
- **Riesgos/limites:** alineacion, etiquetas de 32/64 bits y orden del render requieren prueba; no inferir exito desde QEMU x86.

### B4 - Exclusividad de servicios HLE

- **Tipo:** correccion. **Estado:** propuesto, sin nivel 1 para el cierre global de servicios.
- **Problema y ubicacion:** `runtime/bare/libc_shims.c` deja HLE no listados sin lock y `me1_gnm_dispatch` accede a globales de `gnm_driver.c`; con dos ejecutores pueden solaparse.
- **Dependencias:** definir servicios puros/reentrantes y orden de locks; prerequisito de 2C-1.
- **Cambio minimo:** lock de captura para servicios no declarados reentrantes, o al menos `gnm_lock` para GNM, sin retenerlo a traves de esperas bloqueantes.
- **Aceptacion:** comprobador de propietario unico por servicio en QEMU con dos CPU y Switch durante la puerta completa; cero entradas simultaneas no permitidas y sin deadlocks.
- **Evidencia:** auditoria de servicios y globales en la revision.
- **Riesgos/limites:** el bombeo PM4 puede ceder incluso en 1C; un lock amplio mal situado introduce inversion o bloqueos.

### B5 - Contencion del puente y de invalidaciones

- **Tipo:** optimizacion. **Estado:** propuesto, sin nivel 1 para el cambio combinado.
- **Problema y ubicacion:** `lift_videocore_bridge.c` toma `bridge_lock` antes de filtrar HLE; `backend.cpp` serializa invalidaciones con `api_mutex` durante submit/present.
- **Dependencias:** instrumentacion por frame y regresiones de memoria; el filtro previo es dependencia del experimento 2C-0 propuesto.
- **Cambio minimo:** filtrar actividad/nombre antes de `bridge_lock`; estudiar cola de rangos con lock corto, aplicada bajo `api_mutex` antes del siguiente submit/present.
- **Aceptacion:** medir esperas/contencion antes y despues con A/B equivalente; regresiones Bink/dirty y validacion de invalidaciones anteriores al siguiente submit.
- **Evidencia:** analisis S3/S4 de la revision; no hay tiempo medido por lock en consola.
- **Riesgos/limites:** demostrar orden y visibilidad para escrituras concurrentes y no perder invalidaciones; mejora de rendimiento no garantizada.

### B6 - Contencion de TLS y servicios guest

- **Tipo:** optimizacion. **Estado:** propuesto, sin nivel 1 para el cambio descrito.
- **Problema y ubicacion:** `lift_threads.c` usa `thread_lock` para `me1_key_get/set`; `libc_shims.c` usa un `sync_lock` compartido por multiples objetos.
- **Dependencias:** demostrar propiedad exclusiva de cada fila, publicacion/reciclado de slots y medir contencion antes de fragmentar el lock de servicios.
- **Cambio minimo:** acceso por el propietario a su fila TLS y contador de claves atomico; fragmentar servicios por handle solo si los datos lo justifican.
- **Aceptacion:** contratos TLS, reutilizacion de slot y concurrencia sin carreras, mas medidas comparables de contencion y progreso.
- **Evidencia:** inspeccion de la revision de propiedad de `g_tls_values` y locks.
- **Riesgos/limites:** la limpieza por otro hilo o el reciclado pueden invalidar la premisa de propietario unico; no asumir ganancia sin medidas.

### 2C-0 - Un nucleo guest y otro para render

- **Tipo:** optimizacion/experimento. **Estado:** propuesto, sin nivel 1 para este experimento; la composicion nativa 1C existente no es 2C-0.
- **Problema y ubicacion:** guest, CP, PriorityPendingOps y audio pueden competir por nucleo/prioridad; afinidad en `lift_threads.c`, creacion de hilos renderer y `lift_audio_sw2.c`.
- **Dependencias:** filtro de B5; registrar primero mascaras/prioridades reales y preservar serializacion guest, PM4 y locks.
- **Cambio minimo:** mantener un solo nucleo guest y fijar hilos de render/audio seleccionados a otro nucleo disponible.
- **Aceptacion:** A/B con misma entrada, artefactos, pacing, afinidades y ventana; hitos equivalentes, FPS y tiempos por etapa, con prioridad/mascara registradas en hardware.
- **Evidencia:** propuesta de la revision; nativo 1C tiene puerta QEMU aceptada (#538), sin demostrar 2C-0.
- **Riesgos/limites:** puede no existir solapamiento util por locks/drain; el scheduler real debe medirse y QEMU no acredita rendimiento Switch.

### 2C-1 - Dos ejecutores guest

- **Tipo:** optimizacion con prerequisitos de correccion. **Estado:** propuesto, sin nivel 1.
- **Problema y ubicacion:** mascara de un bit en `native_core_mask` de `lift_threads.c` limita guest; habilitar dos bits expone orden debil, carreras y perdida de despertares.
- **Dependencias:** B1-B4 cerrados, instrumentos de propiedad/progreso, pruebas de 1C y reserva de pruebas.
- **Cambio minimo:** solo tras esas puertas, seleccionar dos nucleos validos de `process_mask` y conservar el resto de la semantica.
- **Aceptacion:** contratos de waits/sema/doble join y litmus B1-B3 en Switch, detector de doble ejecucion y watchdog de starvation; comparar hitos y semantica 1C/2C con entrada identica.
- **Evidencia:** propuesta y matriz de pruebas de la revision; 1C QEMU llego a IME (#538), no prueba 2C.
- **Riesgos/limites:** latencias de scheduler, memoria debil y observadores pueden alterar tiempos; comparacion guest por semantica, no igualdad byte a byte de un estado no determinista.

### W1 - Despertares y cesion nativa

- **Tipo:** optimizacion/medicion. **Estado:** nivel 2 para las pruebas de componente documentadas en rama experimental `348aa34a`; A/B requerido pendiente, sin revision de promocion ni integracion.
- **Problema y ubicacion:** `libc_shims.c`, `lift_sync.{c,h}` y `lift_threads.c`: shards y yield-before-sleep se introducen juntos, por lo que no se conoce su contribucion individual.
- **Dependencias:** conservar composicion nativa experimental separada y A/B pausado; misma entrada, pacing y reserva exclusiva QEMU.
- **Cambio minimo:** conmutadores u objetos para separar shards y yield; agregar contadores de despertares con predicado falso y wait-graph.
- **Aceptacion:** matriz 2x2 con al menos cinco corridas intercaladas por brazo, corpus/ELF/imagen, pacing y CPU equivalentes; hitos sin regresion e intervalo de confianza de mejora que excluya cero.
- **Evidencia:** revision de `348aa34a`; comparacion de contrapresion #531 y A/B nativo pausado documentado en estado actual.
- **Riesgos/limites:** shards pueden revelar una notificacion ausente; yield puede girar cuando un hilo cuenta como ejecutable pero esta bloqueado. No promocionar por una comparacion incompleta.

## GC y gestion de memoria

### G1 - Staging compartido con descargas prioritarias

- **Tipo:** correccion. **Estado:** GC base implementado (nivel 1); el cierre de este riesgo sigue pendiente y la prueba GPU-dirty sigue pendiente.
- **Problema y ubicacion:** `texture_cache.cpp` difiere descargas async prioritarias que comparten `download_buffer`; `buffer.cpp`/scheduler pueden reutilizar el anillo antes de que el consumidor CPU prioritario haya terminado.
- **Dependencias:** resolver vida de staging por consumo CPU o drenar operaciones prioritarias; reparar el banco conforme al cierre de dependencias #568/#570.
- **Cambio minimo:** antes de reutilizar el rango, esperar consumo prioritario ademas de GPU; alternativa estructural: liberar staging por consumo CPU.
- **Aceptacion:** wrap forzado dentro del mismo lote con textura async en vuelo; bytes GPU-dirty recuperados y tracker exactos; el control negativo del orden antiguo debe fallar.
- **Evidencia:** revision seccion 2.2; `43b63ce7` corrige capturas por valor pero no acredita el wrap compartido. Banco bloqueado antes del callback por ODR/ABI (#570/#571).
- **Riesgos/limites:** Finish+Pop normal no consume necesariamente cola prioritaria; callbacks bajo lock no deben diferir mas trabajo; proteger teardown y escrituras CPU posteriores.

### G2 - Coherencia de lectura GPU a CPU

- **Tipo:** correccion. **Estado:** propuesto, sin nivel 1 para el cierre dependiente de coherencia.
- **Problema y ubicacion:** `buffer.cpp` invalida al grabar, antes de que GPU escriba; callback de descarga puede leer datos viejos si la memoria no es coherente.
- **Dependencias:** G1 y medicion de `is_coherent` en el dispositivo real; la descarga sincrona de texturas comparte el riesgo.
- **Cambio minimo:** registrar coherencia e invalidar el rango despues de completar GPU y antes de que el callback CPU lea, cuando corresponda.
- **Aceptacion:** patron GPU conocido comparado byte a byte tras descarga en rutas coherente/no coherente aplicables, con validacion Vulkan limpia.
- **Evidencia:** inspeccion estatica en revision seccion 2.2.
- **Riesgos/limites:** la disponibilidad de memoria no coherente depende del dispositivo; una prueba coherente no cubre la otra ruta.

### G3 - Movimiento y RAII de buffers

- **Tipo:** correccion. **Estado:** regresion de componente implementada y fallos reproducidos en `4054578d`; la correccion y su aceptacion no alcanzan nivel 1.
- **Problema y ubicacion:** `UniqueBuffer` en `buffer.h` mueve sin transportar `device`/BDA y la asignacion sobre destino ocupado no libera el recurso anterior; `Buffer` y crecimiento de `SlotVector` heredan riesgos.
- **Dependencias:** diseno de propiedad/errores de G4; mantener el alcance de referencia durante movimiento y reubicacion.
- **Cambio minimo:** mover los cinco campos, vaciar origen y BDA, liberar destino una vez, self-move seguro y vaciar `mapped_data` movido de `Buffer`.
- **Aceptacion:** VMA real: move-construct, move-assign ocupado, self-move, destruccion unica, crecimiento >2048 y BDA igual al valor Vulkan; conservar tambien regresion con VMA simulado.
- **Evidencia:** `4054578d` reproduce fallos de construccion/asignacion y self-move pasa; revision seccion 2.3.
- **Riesgos/limites:** el harness actual usa destructor real con VMA simulado, no GPU; `SlotVector::insert` es noexcept y no debe ser el punto de un fallo lanzado.

### G4 - OOM, punto seguro y rollback

- **Tipo:** correccion. **Estado:** diseno propuesto, sin nivel 1 para el cierre; diagnostico 513567a1/composicion 288fcc6d separados y condicionados segun #572.
- **Problema y ubicacion:** `UniqueBuffer::Create`/`CreateBuffer` abortan ante fallo VMA; GC durante una operacion puede invalidar referencias, overlaps, staging y descriptores. OOM de 08 confirmado en `buffer.cpp:89`.
- **Dependencias:** G1-G3, vida de operaciones prioritarias, identificacion de build/run y persistencia del diagnostico, y punto seguro sin preparacion activa.
- **Cambio minimo:** fabrica con error fuera de `SlotVector::insert`, reclamacion solo en `Rasterizer::OnSubmit` con guarda de preparacion, y re-resolucion de overlaps/indices desde datos originales tras GC.
- **Aceptacion:** inyectar OOM en N-esima creacion real: primer fallo/segundo exito, dos fallos, cero victimas y fallo durante preparacion; verificar invariantes de slots, page_table, LRU, contabilidad VMA, destruccion unica y bytes GPU-dirty, sin terminate ni bucles.
- **Evidencia:** log de 08 #563; revision seccion 2.3; diagnostico/composicion arriba. No hay prueba de que GC habria evitado este OOM.
- **Riesgos/limites:** no se conoce uso/tamano de la peticion de 08; `SlotId` carece de generacion, referencias pueden quedar obsoletas y no debe intentarse recuperar durante preparacion.

### G5 - Coste de sincronizacion de GC

- **Tipo:** optimizacion. **Estado:** propuesta, sin nivel 1 para la alternativa condicionada a wrap.
- **Problema y ubicacion:** variante `Finish+Pop` por victima en `buffer_cache.cpp` puede serializar hasta 64 veces por GC, incluso sin descarga util.
- **Dependencias:** G1/G2 y pruebas de integridad; no sustituir seguridad por menor numero de waits.
- **Cambio minimo:** calcular si el siguiente `Map` va a envolver y drenar normal y prioritarias antes del wrap; mantener drenaje al final del lote, o usar liberacion por consumo.
- **Aceptacion:** pruebas G1 de wrap/textura async y bytes exactos, mas cuenta de Finish por GC y A/B del coste.
- **Evidencia:** analisis de la revision seccion 2.2, no medicion en juego de la alternativa.
- **Riesgos/limites:** `WouldWrap` y reservas deben compartir las mismas reglas; una reduccion de waits no acredita vida segura del staging.

## Instrumentacion por frame

- **Tipo:** medicion. **Estado:** componente CPU opt-in `9107388e` implementado y con pruebas de componente; instrumentacion completa por frame propuesta, sin nivel 1 para renderer/GPU ni integracion en candidato.
- **Problema y ubicacion:** faltan tiempos comparables de guest/HLE, PM4, shaders, caches, dirty-scan/XXH3, grabacion, espera GPU, present y locks; `lift_dispatch.c`, `lift_threads.c`, bridge, backend y renderer.
- **Dependencias:** reloj monotono e identidad comunes, jerarquia de intervalos y sink acotado fuera de locks; definir CPU de hilo frente a tiempo transcurrido y conservar A/B equivalente.
- **Cambio minimo:** medir F pared, G guest, R CPU CP por etapa, S dirty-scan separado, W espera GPU, locks, afinidad/prioridad y CPU Bink; tomar snapshots acotados sin alterar semantica.
- **Aceptacion:** pruebas con reloj simulado y anidamiento, medicion de sobrecoste ON/OFF y A/B en hardware con misma escena/entrada y diagnostico comparable; reportar distribuciones y no sumar intervalos inclusivos.
- **Evidencia:** `9107388e` pasa pruebas de su componente CPU y mide **+15,43 %** de mediana en microarnes host especifico, no en juego ni Switch. Sus tiempos son elapsed atribuido, no CPU de hilo ni tiempo GPU. Detalle: [informe CPU](https://github.com/aignis/mele-nx2/tree/9107388e/docs/reports/cpu-budget-20261124). Los bytes de DirtyScanner son entradas a hash, no tiempo (#566).
- **Riesgos/limites:** sesgo de muestreo determinista, overhead y perturbacion de scheduling; 9107388e no esta incluido en el candidato inmediato y no extrapolar el 15,43 % a FPS.

## Orden recomendado

1. Cerrar la correlacion y persistencia del diagnostico OOM (#572), revisar composicion y obtener evidencia real por peticion antes de atribuir causa. En paralelo, instrumentar tiempos con overhead controlado.
2. Reparar el banco GC mediante cierre completo de dependencias y verificacion del enlazado; completar G3 y pruebas G1/G2 con controles negativos. Implementar y comprobar G4 en punto seguro; optimizar G5 solo manteniendo las garantias.
3. Usar las mediciones por etapa para priorizar reduccion de trabajo por frame o esperas; aplicar B5 y evaluar 2C-0 con A/B equivalente si los resultados lo justifican.
4. Mantener W1 experimental hasta su matriz A/B; abordar 2C-1 solo tras B1-B4 y sus litmus/contratos en hardware. B6 requiere medicion y pruebas de propiedad antes de cambiar locks.

## Historial de actualizaciones

- **2026-11-24:** seguimiento inicial derivado de la revision local y resultados posteriores #563-#572. Se distinguen propuestas, componentes experimentales y candidatos de la integracion oficial; no se declara ningun resultado de consola adicional.
