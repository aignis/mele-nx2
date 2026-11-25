# T52: destinos de memcpy, memmove y memset

Base: `d1f382b70b50c0e110e68abe2c04e1d50fc45be8`. Rama `e1/t52-libc-publication`.
Se protegen los tres proveedores encontrados al seguir las rutas de T48: `lift_fast_mem*`, el atajo de memoria de `host_shim_hit_inner` y los bucles del dispatcher bare `hle_dispatch_body`. No se modifica la selecci?n de proveedores ni se habilita la composici?n gr?fica.

## Contrato aplicado

`lift_guest_write.h` reutiliza acquire/release del contrato de reservas de rango. Despu?s de las comprobaciones de direcci?n y longitud preexistentes, cada operaci?n no vac?a adquiere exactamente `[dst,dst+n)`, ejecuta su copia o relleno y libera el token. Las tres rutas verifican que no se conserva un mutex de servicio. Cero y UINT64_MAX se rechazan como tokens inv?lidos antes de escribir. El rango de origen sigue valid?ndose en las copias, sin convertir el origen en una salida ni hacer una instant?nea anticipada. Las lecturas del origen y el orden de memmove permanecen dentro de la operaci?n protegida.

Una longitud cero conserva las comprobaciones y el retorno originales y no llama al proveedor. Las direcciones o longitudes inv?lidas conservan el retorno cero y los contadores de protecci?n de su ruta. `lift_fast_memmove` conserva su delegaci?n en `lift_fast_memcpy` y adquiere una ?nica reserva. Los bucles bare de memmove conservan la copia hacia delante/hacia atr?s y el caso de origen igual al destino. Se conserva tambi?n la extensi?n preexistente de memcpy solapado: bare copia hacia delante; el atajo exterior y las funciones r?pidas usan memmove. La prueba compara cada ruta contra su propia base, sin imponer a memcpy un comportamiento nuevo.

Las notas de memcpy y heapwatch permanecen antes de adquirir. La invalidaci?n de video_core, los observadores y el resto del dispatcher permanecen despu?s de liberar. No se invoca un servicio, callback ni asignaci?n de memoria desde la secci?n reservada; no hay buffer temporal nuevo. Los modos cooperativo y CPU_ONLY no a?aden referencias al proveedor de reservas. Los dos Makefiles registran la dependencia del nuevo header para los tres objetos.

## Comprobaciones

`unit-results.json` conserva 104 comandos con el resultado esperado. Se ejecutan 34 casos por ruta: tama?os 1/64/8190, destino sin alinear que cruza p?gina, longitud cero normal y en el ?ltimo byte de la arena, extremo exclusivo inv?lido, desbordamientos, origen/destino inv?lidos y solapamiento en ambos sentidos; memmove a?ade origen igual al destino. Host recorre las tres rutas. AArch64 recorre esas tres y, adem?s, las rutas r?pida y exterior a trav?s del trampol?n reci?n generado con `scripts/gen_fast_trampoline.py`. Son 272 casos del candidato y 272 de la base exacta, con trazas completas id?nticas entre ambos; `route-coverage.json` detalla retornos, bytes, contadores, notas e invalidaciones.

El trampol?n usa metadatos de importaci?n sint?ticos de tres entradas y el cuerpo productivo del dispatcher. La envoltura existente `tests/e2_fast_libc/trampoline_test.S` comprueba x8?x15, NZCV, valor de retorno y que el RSP guest avanza exactamente ocho bytes. El getter de contexto de esta prueba es un almacenamiento aislado; no acredita el binding de contexto de una sesi?n Horizon. Las instrucciones y ABI del trampol?n no se cambiaron. Los 72 controles negativos cubren las tres primitivas en cada ruta/arquitectura con token cero, token UINT64_MAX y mutex de servicio retenido: todos abortan con el destino intacto, antes de la escritura. Los canarios comprueban los 16 KiB completos alrededor del destino. Se verifica que la invalidaci?n ocurre con el token ya liberado y que los diagn?sticos mantienen sus contadores originales.

`vulkan-results.json` conserva 102 cruces reales video_core/VMA/lavapipe: 17 casos por cada una de las tres rutas, candidato y base. Pasan las 51 ejecuciones del candidato. Las 39 ejecuciones de base que modifican datos terminan con el negativo esperado 42: el readback pierde la escritura. Los casos vac?os y de memmove al mismo destino pasan tambi?n en la base porque no cambian bytes; no se presentan como controles de p?rdida. Los negativos pierden 1, 12, 48, 64 u 8190 bytes seg?n el caso. En solapamientos, algunos bytes del resultado pueden coincidir con la imagen de GPU: se coteja el buffer completo y el n?mero exacto registrado, sin atribuir p?rdida a bytes iguales.

El escritor ejecuta los cuerpos C reales contra un alias MAP_SHARED del backing de video_core. El recurso GPU mide 16 KiB en 0x0c002000 y el destino empieza en 0x0c002fff; el tama?o grande cruza dos l?mites de p?gina. Una ventana de banco de 16 MiB conserva la configuraci?n aceptada de T37/T40. El readback sigue BufferCache::ReadMemory y la copia real TryWriteBacking. El banco detiene esa copia, fuerza la adquisici?n concurrente y comprueba que el escritor espera mientras una reserva disjunta progresa. Para los solapamientos se prepara el mismo patr?n de origen en CPU y GPU; la expectativa representa la copia despu?s de retirar el readback. No se toma una instant?nea del origen en la implementaci?n. La comparaci?n final verifica todos los bytes descargados, incluidos los que no pertenecen al destino. El banco recorre la entrada s?ncrona de descarga; no a?ade una acreditaci?n de descargas diferidas o carreras ajenas a esa ruta.

Las direcciones bajas del banco quedan fuera del filtro productivo de invalidaci?n 0x40000000?0xe0000000. El cruce acredita exclusi?n y conservaci?n de bytes ante readback; la prueba AArch64 con destino 0x40000fff comprueba separadamente el orden y el rango de las llamadas de invalidaci?n mediante su stub. No se atribuye al banco la correcci?n completa de cach? del NRO. Se reutiliza el grafo upstream de T40; `artifact-hashes.json` identifica sus objetos y bibliotecas exactos.

`check_sdk.py` compila nueve objetos con devkitA64/A78C/soft TLS: las tres fuentes en cooperativo, native2 y CPU_ONLY. Cada objeto native2 conserva referencias fuertes a acquire/release, ausentes en los otros modos. La auditor?a del archivo con nueve miembros no encuentra MRS TPIDR_EL0 ni instrucciones prohibidas/CNTVCT. Los objetos usan las fuentes completas y el generador de libc de plataforma. Las pruebas funcionales usan un reemplazo de la instrucci?n del reloj en la copia de fast_libc para que el banco host pueda compilarla; ese helper de reloj no se ejecuta y los cuerpos de memoria permanecen exactos. El SDK compila el reloj original CNTPCT de Switch.

Los dry-runs de ambos Makefiles confirman que las nuevas dependencias compilan cada .c correcto y no el header. Pasan tambi?n el banco AArch64 preexistente `memory_smoke.c` en modo cooperativo y CPU_ONLY y el contrato FIOS de T51. No hubo QEMU simult?neos. No se repiti? el arranque completo hasta IME ni se construy? un NRO, pues el alcance de esta entrega es el contrato de estas primitivas.

## Evidencia y reproducci?n

Con directorios de salida nuevos y QEMU libre:

```
python3 -B tests/t52_libc_publication/run.py /home/icasula/t52-unit-new
python3 -B tests/t52_libc_publication/build_vulkan.py /home/icasula/t52-vulkan-new
python3 -B tests/t52_libc_publication/check_sdk.py /home/icasula/t52-sdk-new
```

El banco Vulkan necesita los artefactos previos T37/T40 en las rutas de sus comandos. `evidence.tar.gz` contiene fuentes generadas, comandos, logs, buffers finales y esperados y listados de SDK. `source-hashes.json`, `artifact-hashes.json` y `evidence-hashes.json` permiten cotejarlos. Se conserva tambi?n el primer error de compilaci?n del banco, causado por el escape de una cadena de log, corregido sin cambios en el runtime. Evidencia local completa: `/home/icasula/e1-t52-evidence/`.

No queda un escritor pendiente dentro de memcpy/memmove/memset en los tres puntos inventariados. Contin?a `host_writers_complete=false`: qsort/Execute_once, otras salidas directas de strings/formato/servicios, heap, shims generados y escritores as?ncronos siguen fuera de esta certificaci?n. Los callbacks y los proveedores efectivos deber?n cotejarse en el ELF/mapa final de Switch; el mapa de T48 era del mock. Las dos salidas del backend paced PC de audio siguen delegadas desde T50. `pending-writers.json` conserva este l?mite para E2.
