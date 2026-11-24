# E3: getter por submit y fallo de reemplazo antes de BUFFER_CREATE

## Entrega a E2

Cabecera C: `runtime/switch/source/lift_gc_submit.h`.
`lift_vc_gc_submit_snapshot(LiftGcSubmitSample*)` copia el último resultado completo;
retorna 1, 0 antes de la primera publicación o -2 si la copia está ocupada.
No llama a Vulkan, al tracker ni al disco. El publicador es el único CP de BufferCache.
Si el sampler tiene el bloqueo al publicar, se conserva el último submit publicado:
el consumidor debe comprobar `submit`, sin asumir que una lectura aporta datos nuevos.
No contiene ni duplica estadísticas VMA ni presupuesto del driver.

El bloque de versión 1 ocupa 192 bytes: dos u32 (`version`, `size`) y 23 u64,
en el orden exacto de la cabecera. Kind 14 copia ese bloque al sink little-endian
(x86-64 y AArch64 de estos destinos). La ABI C no admite punteros ni padding variable.
`submit` es `gc_tick` de entrada (primera llamada 0). Se incrementa al salir de
RunGarbageCollector, también por debajo del umbral. Una preparación anidada que
no llama al GC tampoco avanza este reloj. No es tiempo de pared ni número de flips.

Los contadores de expulsión/omisión se reinician cada llamada y se publican al salir.
`evicted_bytes` mide expulsión lógica limpia; no prueba liberación física VMA.
`omitted_reason_bytes[6]` usa el orden tracker GPU, rango GPU, CPU, DMA, imagen, picked.
Puede contar un buffer por varios motivos: su suma no equivale a omitted_bytes.
`dma_marked_count/bytes` cuenta primeras transiciones uses_dma desde la llamada anterior;
la herencia en una fusión se representa con JOIN_OVERLAP, sin otro incremento.

El barrido seco completo ocurre antes del GC cada 32 llamadas (incluida 0), aun bajo
el umbral. `age_sample_submit` identifica la antigüedad de los campos persistentes,
`age_period_submits=32`, `age_threshold` es el umbral en esa muestra.
Los tramos de `age_bytes` son [0,32), [32,80), [80,160), [160,320), [320,infinito).
Edad = submit de muestra menos último tick LRU. Unidad de todos los tamaños:
Buffer::SizeBytes(), no tamaño VMA, no unión de direcciones ni memoria externa.
El barrido cuenta solo LRU activo (no asignaciones pendientes de destrucción).
`eligible_clean_*` cubre el LRU completo antes de aplicar cuota/tope de 512 del GC.
E2 puede leer este snapshot a su cadencia de 5 s: no debe sumar snapshots repetidos.
Para agregación exacta por submit se consume kind 14, comprobando pérdidas del sink.

## Binding del diagnóstico de E2

Aplicar `scripts/t8_gc_trace_fatal_overlay.py:apply(root)` después de generar el
fatal de punto 2 y el añadido VMA JSON de E2, antes de compilar. La función requiere
el archivo generado `include/t8_buffer_fatal_diag.cpp` y falla si no reconoce su ancla.
No modifica las fuentes de E2 ni abre descriptores: llama al `persist_fatal` existente
sobre `buffer_fatal_fd`. Es el mismo escritor que persiste el mínimo terminal.
Orden: mínimo terminal de E2 y JSON opcional; contexto E3 con fsync por línea;
resultado fallido de traza; flush terminal del sink (drenaje/fsync/cierre); abort.
E2 conserva los contadores VMA, JSON y propiedad del sink y del descriptor fatal.

La cabecera `t8_gc_request.h` mantiene contexto de pila durante TryMakeBuffer.
En host usa TLS; en Switch usa un publicador CP con identificación por
svcGetThreadId, sin TLS del compilador. Otro hilo nunca hereda el contexto CP.
La petición se instala después de ResolveOverlaps y antes de construir el reemplazo.
Tiene identificador u64 monotónico por sesión/CP, origen 1=CreateBuffer sin fuentes,
2=reemplazo para JoinOverlap, dirección y longitud originales solicitadas y cobertura
final alineada. Las fuentes conservan `(id,generation)`, dirección y tamaño.
Al abortar se vuelcan sin asignar memoria y sin depender de admisión de traza:
`T8_GC_REQUEST` seguido por exactamente `sources` líneas `T8_GC_SOURCE`, ordinal 0..N-1.
Se correlacionan con build/run del registro T8_BUFFER_FATAL inmediatamente anterior;
para una importación combinada usar (build,run,request,id,generation), nunca id solo.
Una escritura parcial se detecta por ausencia de ordinales; un fallo de SD no puede
convertirse en persistencia garantizada. La cola llena no impide este diario.

## Eventos aditivos de esquema 5b v3

Los kinds 2–10 siguen idénticos. Los consumidores deben aceptar los kinds aditivos
11–14; no se cambia su interpretación de las víctimas ya existentes. No se cambia el envelope versión 1.

- 11 ALLOCATION_REQUEST: `<5Q2I` (48 bytes), request, address, requested,
  final_address, final_size, sources, origin; antes de TryMakeBuffer/VMA.
- 12 ALLOCATION_SOURCE: `<QIIQQQ` (40 bytes), request, ordinal, id, generation,
  address, size; uno por buffer vivo absorbible, antes de VMA.
- 13 ALLOCATION_RESULT: `<QIQi` (24 bytes), request, id, generation, VkResult.
  Éxito: después de BUFFER_CREATE y antes de JOIN_OVERLAP. Fallo: generation=0 e
  id=0, antes del flush/abort; VK_SUCCESS con generation=0 denota fallo BDA según
  el `cause=bda_zero` del mínimo terminal. Nunca implica BUFFER_CREATE.
- 14 SUBMIT_SAMPLE: `<II23Q` (192 bytes), la cabecera descrita arriba, al salir
  de cada llamada de GC; envelope_submit coincide con sample.submit.

Orden normal: REQUEST, SOURCE*, VMA éxito, BUFFER_CREATE, RESULT éxito,
JOIN_OVERLAP*, destrucciones físicas diferidas BUFFER_DESTROY.
Orden de fallo: REQUEST, SOURCE*, VMA fallo, mínimo/contexto persistido,
RESULT fallo (si admitido), estado terminal del sink, SIGABRT.
No JOIN ni CREATE ni destrucción de las fuentes por una petición fallida.
No se restan bytes por REQUEST, SOURCE, RESULT ni JOIN; solo BUFFER_DESTROY.
Ante pérdidas de traza el diario es la autoridad para la petición fatal y las fuentes;
no inventar un pico exacto de memoria a partir de una traza incompleta.

## Reproducción y ejemplo

`python3 scripts/t8_gc_submit_test.py <directorio-ext4-nuevo>` reutiliza el banco
cerrado de 769f229e, verifica las cabeceras ABI heredadas y recompila buffer_cache,
buffer y vk_instance, además del test y el sink real de E2. No toca pruebas de E1.
`python3 scripts/t8_gc_submit_verify.py <directorio>` valida normal/abort/abort-full.
`python3 tools/decode_gc_submit.py <directorio>/normal/trace.bin` decodifica los kinds.
La inyección sustituye solo el retorno de vmaCreateBuffer en el generado de test;
atraviesa ResolveOverlaps, TryMakeBuffer, UniqueBuffer y el fatal productivos.
Las corridas abort no tienen muestreador; abort-full además satura la cola.

Ejemplo de los valores esperados y verificados por el banco: submit 0,
age_sample_submit 0, age_period_submits 32, age_threshold 0 forzado;
age_bytes=[19431424,0,0,0,0], eligible_clean_bytes=131072,
eligible_clean_count=3, evicted_bytes=98304, evicted_count=2,
omitted_bytes=16941056, omitted_count=510, dma_marked_count=2,
dma_marked_bytes=131072. El muestreo seco incluye el limpio tras el candidato 512.
La petición fatal 7 tiene sources=1, requested=final_size=131072; fuente id=5,
generation=6, size=65536. La suma absorbible no se confunde con cobertura ni con
bytes liberados; la asignación fallida aporta cero bytes vivos nuevos.

La comprobación de cadencia recorre 33 llamadas: 1–31 conservan age_sample_submit=0;
32 publica age_bytes=[65536,19333120,0,0,0]. Las llamadas por debajo del umbral
publican cero expulsiones, omisiones y nuevas marcas DMA, sin repetir el delta anterior.

El objeto de sonda devkitA64 O2 del binding Switch acredita cero MRS TPIDR_EL0 y
cero símbolos TLS; usa svcGetThreadId. Esta comprobación no sustituye la auditoría
ISA del ELF/NRO compuesto que corresponde a E2.
