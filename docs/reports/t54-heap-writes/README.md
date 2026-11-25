# T54: escrituras guest del heap

Base `4232ac3e9f5c6a982e110a0da4733cc1ff005d25`; rama `e1/t54-heap-writes`. Se cubren el asignador reutilizable de lift_heap.c y sus cuatro entradas r?pidas, y el fallback de libc_shims.c con sus aliases Mspace. El algoritmo de lift_heap_core.c permanece id?ntico al de la base, comprobado por hash.

## Propiedad y reservas

El nuevo LiftHeapGate serializa cada dominio con una marca host de operaci?n activa. Se toma el mutex existente para reclamar la operaci?n, se suelta antes de adquirir la reserva de memoria y se conserva la marca hasta terminar la publicaci?n. Los dem?s asignadores esperan en una condici?n; el mutex queda disponible durante la espera de GPU. Las consultas at?micas de top siguen sin entrar recursivamente al gate. Los nombres HLE ajenos al heap no entran al proveedor ni inicializan su estado.

Se reserva conservadoramente el dominio completo de cada asignador durante la consulta y modificaci?n de metadatos y datos. En AArch64 son [g_heap.base,0x40000000), normalmente desde 0x10001000, y [0x10000000,0x40000000) para bare. Esto incluye headers, enlaces libres, tags de vecinos descubiertos durante coalescing/split, relleno de calloc/ME1_HEAP_ZERO y copias de realloc/Reallocalign. No se espera una reserva bajo g_heap_lock o alloc_lock ni se toman otros locks mientras est? viva. El gate da exclusi?n sobre el estado host, incluso antes de adquirir y despu?s de liberar el intervalo.

Esta elecci?n cubre el recorrido sin un plan optimista que consulte headers mientras los modifica una descarga. Tiene un coste material: una operaci?n puede detener escrituras de otro hilo en bloques distintos del heap, especialmente durante un relleno o copia grande. El rango, de aproximadamente 768 MiB, solo ocupa una entrada de la tabla de reservas: no asigna ni copia esa cantidad de memoria. La contenci?n y duraci?n en Switch quedan pendientes de medir. Esta entrega no acredita una mejora de FPS.

PosixMemalign prepara sus ocho bytes de salida y los publica con otra reserva despu?s de liberar el dominio del heap, conservando la propiedad l?gica hasta terminar. El fallback protege del mismo modo los 32 bytes de MspaceMallocStats. Las salidas pueden estar fuera del heap. Diagn?sticos de free/realloc inv?lidos se capturan durante la transacci?n y se imprimen despu?s de liberar, al igual que las notificaciones de invalidaci?n existentes. La cach? at?mica de top del asignador reutilizable se publica despu?s de la salida secundaria. El cursor at?mico del bump allocator bare conserva su orden de actualizaci?n anterior.

Sin instrumentaci?n se mantiene el mutex f?sico durante la operaci?n. CPU_ONLY conserva el gate pero no llama al proveedor de reservas. No hay asignaci?n din?mica nueva para el control de propiedad; se usan condiciones y estado de tama?o fijo. Las dependencias de los dos Makefiles obligan a recompilar los objetos afectados al cambiar el gate o el helper de reservas.

## Correcciones del fallback

Se conserva un solo cuerpo de cada algoritmo bare, movido a bare_heap_body. La recursi?n interna de realloc/Mspace comparte la transacci?n instrumentada; la ruta sin instrumentaci?n conserva hle_dispatch_same y su seguimiento de profundidad de servicio.

El control sobre la base confirm? dos defectos previos. Reallocalign pasaba el puntero antiguo como alineaci?n y devolv?a memoria sin copiar el contenido; ahora usa los argumentos size/alignment, copia el m?nimo entre tama?o anterior y pedido y libera el bloque original solo tras ?xito. Realloc pod?a redondear UINT64_MAX a cero y devolver el bloque antiguo como suficiente; ahora rechaza ese desbordamiento sin tocar el bloque. Los controles de la base fallan en ambas arquitecturas, mientras el candidato verifica alineaci?n, contenido y validez/free del original tras fallos.

El bound check de la salida Posix del asignador reutilizable usa resta para evitar wraparound. La copia Mspace lee los 38 registros de la ABI, manteniendo a cero las dos posiciones adicionales del temporal; no lee fuera del array de argumentos. Los retornos y diferencias de comportamiento ya existentes entre el asignador reutilizable y el fallback se conservan fuera de las correcciones indicadas, incluido realloc(p,0).

## Contratos host y AArch64

`unit-results.json` contiene 416 comandos con resultado esperado. Hay 142 casos ordinarios del candidato, 134 pares de resultados y bytes id?nticos a la base, cuatro negativos de los dos defectos bare y cuatro casos exclusivos para el bound check de salida desbordada. Se cubren malloc/calloc cero y no cero, enlaces de free, reutilizaci?n/split, grow/move/shrink de realloc, OOM/desbordamiento conservando el original, alineaci?n v?lida/inv?lida, Reallocalign, Posix con ?xito/ENOMEM, estad?sticas y free/realloc inv?lidos. Se contrastan las rutas lenta, r?pida con fallback real y bare.

La referencia CPU_ONLY es otra instancia del c?digo actual, con s?mbolos y estado independientes. Las comprobaciones de alineaci?n, contenido, zeros y capacidad de liberar el original son independientes del hash. El estado guest se contrasta en una ventana completa de 64 KiB y en la salida secundaria; se rebajan los punteros host del header bare entre las dos arenas antes de comparar. Las trazas de la base acreditan que la reserva y el cambio de control no alteran los bytes del algoritmo existente. Los casos bare corregidos se eval?an como negativos esperados, no como regresiones aceptadas.

Dos hilos ejecutan por proveedor 1.000 ciclos malloc/realloc/free cada uno, conservando el contenido de sus bloques y las invariantes del core tras el join. El test de espera detiene la primera reserva y comprueba mutex libre, top sin mutaci?n antes de adquirir, progreso de una consulta ajena al heap y segundo asignador esperando en la condici?n. Otro test detiene la publicaci?n de salida: el mutex sigue libre y el segundo asignador contin?a esperando aunque ya termin? la reserva del dominio. Los logs distinguen ambas fases. Doce pruebas de estas esperas pasan en host/AArch64. Noventa y seis inyecciones de token cero/UINT64_MAX cubren metadata, calloc, copias normales/alineadas y ambas fases de salidas; abortan antes de modificar el destino de la transacci?n fallida.

`mode-results.json` contiene 160 comandos: AArch64 cooperativo y CPU_ONLY mantienen los resultados de las 71 rutas ordinarias y los tres recorridos concurrentes, y el diagn?stico ME1_HEAP_BAD_TRACE ejecuta free/realloc inv?lidos con el wrapper que proh?be imprimir bajo reserva. No se solaparon ejecuciones QEMU. `component-results.json` conserva B4 HLE positivo host/AArch64, incluyendo profundidad de propiedad en recursi?n, el contrato FIOS y los dry-runs de los dos Makefiles. Estos ?ltimos comprueban que se compila cada .c y no un header a?adido como dependencia.

## Readback Vulkan y SDK

`vulkan-results.json` contiene 48 cruces reales video_core/VMA/lavapipe: 24 positivos y 24 negativos, ocho patrones en los tres proveedores. Incluyen metadata de bloque nuevo, enlaces de free, reutilizaci?n, calloc, realloc con movimiento, copia alineada, salida Posix y estad?sticas. Cada positivo conserva todos los bytes de la referencia CPU_ONLY y las invariantes del core. Los negativos pierden entre 6 y 108 bytes seg?n el patr?n; pointer/estad?sticas pierden respectivamente ocho y 32. El n?mero exacto de bytes de cada ejecuci?n est? registrado.

Los dos modos usan el mismo binario y la misma implementaci?n corregida. El wrapper del banco omite ?nicamente la reserva seleccionada en el control raw, devolviendo un token de prueba que no ocupa la tabla. As? se prueba la falta de reserva sin confundirla con el defecto anterior de Reallocalign. No existe este bypass en los ficheros de runtime. Para las salidas secundarias se retira solo su segunda reserva; la transacci?n de metadata ya ha terminado cuando se fuerza la descarga que coincide con la salida.

El recurso mide 64 KiB en 0x10000000 y el heap empieza en 0x10001000, con los l?mites productivos de la reserva completos hasta 0x40000000. La salida secundaria empieza en 0x10007fff y cruza p?gina. Solo se mapea en el alias CPU el backing real que usa el caso y el scratch de llamada; el intervalo de reserva no necesita mapear su totalidad para almacenar el token. Se usa la ventana de banco de 16 MiB de T37/T40 desplazada a la direcci?n del heap. En x86 se adaptan ?nicamente las constantes del fallback para usar la geometr?a AArch64; el SDK usa las constantes originales de Switch.

La descarga recorre BufferCache::ReadMemory y TryWriteBacking reales. El banco detiene la copia final, hace que el escritor espere y verifica progreso de una reserva disjunta. El alias MAP_SHARED comparte el backing f?sico, y se comparan los 64 KiB completos despu?s del retiro, no solo el dato pedido. Para las salidas secundarias la imagen GPU contiene la metadata ya actualizada y la salida anterior: el negativo a?sla ese patr?n. Este banco cubre el readback s?ncrono y sus bytes; no sustituye la prueba de Horizon/NVK o la selecci?n final de proveedores.

Los siete objetos SDK de libc_shims y lift_heap (cooperativo, native2 y CPU_ONLY, m?s el diagn?stico native2) compilan para A78C/soft TLS. Referencias fuertes a acquire/release solo en native2; auditor?a sin MRS TPIDR_EL0 ni instrucciones prohibidas/CNTVCT. `stack-usage.txt` conserva los marcos: bare_heap_frame 192 B, bare_heap_body 448 B y dispatcher gen?rico 304 B; wrappers de heap entre 160 y 256 B. lift_heap_core.c permanece sin cambios.

## Reproducci?n y composici?n

Con salidas nuevas y QEMU libre:

```
python3 -B tests/t54_heap_writes/run.py /home/icasula/t54-unit-new
python3 -B tests/t54_heap_writes/check_modes.py /home/icasula/t54-modes-new /home/icasula/t54-unit-new
python3 -B tests/t54_heap_writes/check_components.py /home/icasula/t54-components-new
python3 -B tests/t54_heap_writes/build_vulkan.py /home/icasula/t54-vulkan-new
python3 -B tests/t54_heap_writes/check_sdk.py /home/icasula/t54-sdk-new
```

Vulkan reutiliza los objetos upstream T37/T40 en las rutas registradas. `evidence.tar.gz` contiene comandos, logs, fuentes generadas, referencias independientes, buffers finales/esperados y listados SDK. `source-hashes.json`, `artifact-hashes.json` y `evidence-hashes.json` permiten cotejar el paquete. Evidencia completa local: `/home/icasula/e1-t54-evidence/`.

No quedan escritores propios pendientes dentro de los proveedores de heap asignados. Sigue host_writers_complete=false por otros HLE/direct-memory/strings/formato/guards, escritores transitivos/as?ncronos y shims pendientes. Los dos asignadores se prueban por separado; esta entrega no aprueba mezclar ambos estados de asignaci?n simult?neamente sobre la misma arena. E2 debe cotejar proveedores en el ELF/mapa final de Switch y medir el coste de la reserva conservadora. No se construy? NRO ni se repiti? el arranque completo hasta IME o el men?.
