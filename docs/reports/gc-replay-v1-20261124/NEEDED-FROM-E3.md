# Para E3: datos que faltan para reproducir una decisión

Referencia: esquema v1 de b073777a y transporte b818f2bf. No se solicita reabrir la
política adoptada: faltan los inputs y el cableado para reproducirla en PC.
La fixture experimental de esta entrega no asigna IDs de producción a E3.

1. **Binding de transporte**: kind(s) asignados; dónde viaja la cabecera E3; si el
   payload incluye el registro completo o solo sus 24 B; offsets/alineación y padding
   de cada campo; semántica de seq interior frente al ticket E2. RUN_BEGIN=0 no puede
   ser directamente kind=0 de E2. Precisar serialización entre productores: E2 no
   garantiza orden ascendente de tickets. El replay no puede ordenar a ciegas.
2. **Cabecera/RUN_BEGIN/END**: offset 28 de la cabecera sin definir; la mención
   build_crc en RUN_BEGIN no cabe junto a los tres u64 y contradice la tabla. END:
   confirmar si record_count incluye END y si submit del transporte coincide con
   tick en todos los eventos. Se necesita política/build/run asociados a la sesión;
   el build_id de E2/manifiesto ya puede cubrir build sin añadir un CRC ficticio.
3. **GC_BEGIN (nuevo evento)**: gc_id, tick, modo efectivo (on/off), force/aggressive,
   total_used_memory, min_gc_memory, critical_gc_memory, ticks_to_destroy,
   max_deletions y scan_limit efectivos. Sin esto no se puede saber si debía llamarse
   al GC, qué edad aplicar ni dónde debía parar. Si hay GC sin víctimas, actualmente
   no existe ningún evento que lo identifique.
4. **LRU_UPDATE/TOUCH (nuevo evento) o snapshot previo completo**: buffer id y
   generación, lru_tick y posición/orden estable después de CADA actualización LRU,
   incluidas las posteriores a FIRST_USE. Para GC_BEGIN: cursor/orden de recorrido.
   FIRST_USE solo registra el primer uso y no permite deducir el último uso ni
   desempatar edades. La posición afecta a la cuota de 32/64 y al límite de 512.
5. **CANDIDATE_STATE (nuevo evento o snapshot previo al selector)**: gc_id, id y
   generación, lru_tick y los seis bits de exclusión (tracker GPU, rango GPU, CPU,
   DMA, imagen, is_picked) de los candidatos en orden de recorrido. Registrar estado
   ANTES de la decisión, también en casos omitidos por edad/límites cuando haga falta
   reproducir la parada. GC_DECISION.reason describe el resultado y usarlo como
   entrada independiente repetiría la decisión observada. DMA_MARK y su herencia
   cubren solo una de las seis causas.
6. **GC_END y BUFFER_DESTROY**: gc_id, candidatos recorridos, motivo de parada,
   conteo/IDs/bytes resultantes por GC; en destrucciones gc_id o causa
   (GC/join/otra) e identidad con generación o garantía explícita de no reutilización
   ambigua. Hoy solo puede agruparse por tick, y la coincidencia decisión/destrucción
   no identifica por sí sola las destrucciones ajenas al GC ni varios GCs por tick.
   Confirmar si DeleteBuffer/destrucción física pueden pertenecer a ticks distintos.
7. **Para la futura calibración OOM**: en OOM_CHECKPOINT, solicitud y resultado,
   snapshot coherente por heap de allocated/used/peak, todas las clases de asignación
   (staging, imágenes y recursos retirados incluidos), tamaños VMA y momento efectivo
   de liberaciones diferidas. BUFFER_CREATE.size y GC_DECISION.bytes son lógicos;
   VMA_HEAP dispersos no reconstruyen por sí solos el pico que produjo el OOM.

Mínimo para desbloquear el selector: binding y definiciones de recuento, configuración
GC efectiva, estado LRU/orden y elegibilidad independientes, límites y fronteras por
GC. Se puede elegir un snapshot previo en lugar de una traza completa de cambios;
E3 decide la instrumentación y publica el esquema exacto antes de que el lector lo
consuma. No se inventan eventos de producción ni se cambia la política desde PC.
