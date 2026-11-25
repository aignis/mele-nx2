# T57: salidas escalares de frexp, modf y sincos

Base `6ada75f4d9f453fbab5fb8750f6c791155af79bd`; rama `e1/t57-math-outputs`.

## Entradas y publicaci?n

Se cubren `frexp`, `frexpf`, `modf`, `modff`, `sincos` y `sincosf`. Cinco figuran en el import_map inspeccionado; `modff` tiene implementaci?n, pero no entrada PLT en ese mapa. `route-coverage.json` enumera direcciones, NID, s?mbolos y proveedor. Las seis entradas son reentrantes y no tienen un proveedor alternativo en la tabla r?pida.

El ?nico fichero productivo modificado es `runtime/bare/libm_shims.c`. `frexp/frexpf` publican cuatro bytes del exponente; `modf` publica ocho bytes y `modff`, cuatro. Cada salida escalar validada queda dentro de una reserva exacta, tomada sin lock de servicio y liberada antes de retornar. Se preparan los valores en variables host y se reutiliza `lift_guest_write_begin/end`. No hay asignaci?n din?mica ni TLS nuevo.

`sincos/sincosf` preparan seno y coseno y conservan su orden de escritura: seno primero, coseno despu?s. Cuando los destinos coinciden o se solapan, las dos escrituras comparten una reserva de la uni?n exacta, de hasta 15 bytes. La reserva permanece viva durante ambas copias: la descarga no puede separarlas. Los destinos disjuntos o adyacentes se publican con dos reservas exactas sucesivas, sin reservar el hueco ni anidar tokens. Si solo un destino es v?lido, se publica ?nicamente ese.

Los controles de puntero usan resta para evitar el wraparound de las sumas antiguas. Un puntero nulo o inv?lido no escribe ni pide reserva, y se conserva la otra salida v?lida de sincos. Los controles separados de la base acreditan el fallo antiguo con UINT64_MAX; el candidato rechaza ese destino sin cambiar el retorno ni suprimir otra salida v?lida.

Se conservan los valores enteros y FP, los bits publicados y el selector de retorno. `sincos` sigue siendo una salida void y conserva el canal FP de entrada. La auditor?a comprueba que los kernels num?ricos, los escritores endptr de T56 y todo el c?digo no asignado permanecen id?nticos a la base. No se modifica la matem?tica heredada ni su tratamiento particular de algunos ceros, NaN o infinito.

## Comparaci?n host/AArch64

`unit-results.json` contiene 350 comandos con resultado esperado: 42 compilaciones/enlaces, 28 recorridos ordinarios, 168 inyecciones de token inv?lido, 56 controles de puntero desbordado del candidato y 56 fallos esperados de la base.

Cada recorrido ordinario ejecuta 108 llamadas. Hay 756 pares candidato/base id?nticos entre las siete combinaciones de arquitectura y ruta, m?s 1.512 comparaciones adicionales para cooperativo y CPU_ONLY. Son 3.024 llamadas ordinarias, adem?s de los controles de fallo. Se cotejan los resultados y los 64 KiB completos de la ventana de salidas, con otra p?gina centinela en guest 0.

Se prueban las rutas `hle_dispatch_frame`, `host_shim_hit`, libm directo y el trampol?n AArch64 generado con HLE r?pido activado y las seis celdas vac?as. Los caminos C cotejan selector y bits FP; el trampol?n comprueba RAX, D0, flags, registros guest y consumo de RSP.

Los casos cubren valores positivos/negativos, uno, cero con ambos signos, fracciones, subnormal m?nimo, m?ximo finito, infinito con ambos signos y NaN con payload. Para los destinos se incluyen coincidencia, solapamiento en ambos sentidos, solapamiento de un byte, adyacencia, orden inverso de direcciones disjuntas, nulos, inv?lidos, ?ltimo elemento de la ventana y primera salida v?lida con la segunda fuera de la ventana. El resultado esperado se construye copiando seno y luego coseno, por lo que invertir ese orden cambia los bytes esperados de los casos solapados.

La referencia es otra instancia compilada de libm de `6ada75f4`, con s?mbolos y estado guest propios y sin referencias al proveedor de reservas. `model-bindings.json` registra los listados nm que acreditan esa separaci?n. Los resultados del exponente, la fracci?n y los valores especiales tambi?n se contrastan con libm nativa; seno/coseno finitos del rango habitual tienen un contraste num?rico con tolerancia. La comparaci?n de compatibilidad con la base sigue siendo exacta en bytes.

Los wrappers verifican direcci?n, longitud y orden de cada reserva. Al liberar comprueban los bytes de la transacci?n, incluida la imagen final de una uni?n solapada. Las 168 inyecciones cero/UINT64_MAX cubren salidas escalares, ambas fases disjuntas y uniones coincidentes/solapadas; abortan antes de modificar el destino de la transacci?n fallida. Si falla la segunda fase disjunta, la primera conserva su publicaci?n anterior. Las p?ginas de guarda permiten acreditar los 56 fallos antiguos del bound check sin acceder a otra asignaci?n.

## Readback Vulkan

`vulkan-results.json` conserva 200 cruces reales: 88 positivos con escritura, 88 negativos y 24 controles nulos. Los escalares incluyen valores ordinarios, cero, infinito y NaN. Sincos recorre las dos publicaciones disjuntas en ambos ?rdenes de direcci?n, las dos adyacentes, destinos iguales, solapamiento en ambos sentidos, un byte com?n y casos con una sola salida v?lida.

Cada positivo conserva todos los bytes del resultado de la base y los 64 KiB completos de la ventana. Cada negativo pierde exactamente el rango seleccionado: cuatro u ocho bytes para salidas individuales y de cinco a 15 para uniones parciales. Los controles nulos conservan la ventana sin adquirir reservas.

El banco reutiliza BufferCache/VMA/lavapipe y el backing MAP_SHARED de T37/T40. La descarga pasa por `BufferCache::ReadMemory` y la copia real de `TryWriteBacking`. Su imagen GPU coincide con la referencia salvo en el rango seleccionado, invertido mediante XOR 0x5a. As? son observables tambi?n las publicaciones de ceros o los exponentes de valores especiales. Los positivos comprueban espera del escritor y progreso de una reserva disjunta.

Ambos modos usan el mismo binario actual. Solo el wrapper del banco omite la reserva seleccionada en el negativo; no existe bypass en runtime. Para las dos salidas disjuntas, se elimina solo la primera o solo la segunda reserva y se mantienen las dem?s. Para una uni?n solapada se omite su ?nica reserva y el negativo pierde la uni?n completa. El resultado se compara despu?s del retiro de la descarga y del join del escritor.

La ventana del banco es la de T37 desplazada a 0x0c000000. La referencia usa otro bloque CPU de 64 KiB y el c?digo exacto de la base. Los punteros de salida de esa referencia son distintos y v?lidos; sus valores se componen en el orden original sobre los destinos del caso. Las descargas no pueden modificar ese estado de referencia. Este banco no sustituye Horizon/NVK ni la selecci?n final de proveedores del ELF de Switch.

## SDK y componentes

Los doce objetos SDK ?libc, libm, fast y dispatch en cooperativo, native2 y CPU_ONLY? compilan a O2 para A78C con soft TLS. Las referencias fuertes a acquire/release solo aparecen en native2. `sdk-isa.json` acredita cero MRS TPIDR_EL0 y cero ISA prohibida.

Los marcos locales native2 de libm son 64 B para `m_publish`, 96 B para `m_publish_pair` y 96 B para el dispatcher; `stack-usage.txt` conserva los datos completos. No se a?adieron headers ni se modificaron los Makefiles: las dependencias del helper ya estaban incluidas por T56. Los 378 controles existentes de libm pasan tanto en host como en AArch64, registrados en `component-results.json`.

## Reproducci?n y pendientes

Con salidas nuevas y QEMU libre:

```
python3 -B tests/t57_math_outputs/run.py /home/icasula/t57-unit-new
python3 -B tests/t57_math_outputs/build_vulkan.py /home/icasula/t57-vulkan-new
python3 -B tests/t57_math_outputs/check_sdk.py /home/icasula/t57-sdk-new
python3 -B tests/t57_math_outputs/check_components.py /home/icasula/t57-components-new
python3 -B tests/t57_math_outputs/audit.py /home/icasula/t57-audit-new
```

Vulkan reutiliza artefactos externos T37/T40 en las rutas absolutas de los comandos. La evidencia local est? en `/home/icasula/e1-t57-evidence/{unit-first,vulkan-first,sdk,components}`. `report.py /home/icasula/e1-t57-evidence` reproduce el paquete con esos nombres y la auditor?a de s?mbolos. Los manifiestos guardan hashes de fuentes, objetos/binarios y de cada fuente generada, log y buffer en `evidence.tar.gz`.

No quedan salidas guest propias pendientes en libm: T56 cubre endptr y T57 cubre estas seis variantes. `pending-writers.json` mantiene host_writers_complete=false por formato, guards, streams/ctype, servicios/direct-memory, las dos salidas aplazadas del backend PC de audio y los escritores transitivos/as?ncronos y shims del ELF/mapa final. No se construy? NRO ni se repiti? IME/men?. Falta medir correcci?n y coste en consola.
