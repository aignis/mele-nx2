# T56: publicaci?n de endptr en conversiones num?ricas

Base `1eba72921143ef72f28ddc58c76e1b77288f14ed`; rama `e1/t56-numeric-endptr`.

## Entradas y cambio productivo

Se protegen nueve entradas soportadas: `strtol`, `strtoll`, `strtoull`, `_Stoul`, `_Stoull` y `_WStoul` en libc; `strtod`, `wcstod` y `strtof` en libm. Ocho aparecen en el import_map inspeccionado: `strtof` tiene implementaci?n, pero no entrada PLT en ese mapa. `atof` es un control sin salida y contin?a sin escribir, aunque RSI sea no nulo. `route-coverage.json` enumera direcciones PLT, NID, s?mbolos y proveedor; no hay un proveedor r?pido alternativo para estas conversiones.

Se reserva exactamente `[endptr,endptr+8)` despu?s de calcular el valor y la posici?n en estado host. Se publica el puntero y se libera la reserva antes de retornar. Un endptr nulo o inv?lido no llama al proveedor y no escribe. Las funciones est?n clasificadas como reentrantes: no se espera la reserva bajo un lock de servicio ni se anidan tokens. La adquisici?n no cambia argumentos, posici?n, valor entero o canal FP.

Los ?nicos cambios productivos son las dos publicaciones en `runtime/bare/libc_shims.c` y `runtime/bare/libm_shims.c`, el include del helper en libm y las dependencias de `sw_libm_shims.o` en los dos Makefiles. La auditor?a reconstruye los ficheros originales sustituyendo exclusivamente esos cambios y comprueba su igualdad con la base: los algoritmos de los parsers permanecen id?nticos.

La comprobaci?n antigua de libm `rsi+8<=gsize` pod?a aceptar un destino cercano a UINT64_MAX por wraparound. Se sustituye por `rsi<gsize && 8<=gsize-rsi`, manteniendo el rechazo del puntero nulo. Los controles separados de la base confirman SIGSEGV con UINT64_MAX en los tres nombres FP; el candidato conserva el resultado num?rico y no publica para ese destino. La arena del banco tiene p?ginas de guarda para comprobar el fallo antiguo sin acceder a otra asignaci?n.

Se preserva el comportamiento existente, incluidas sus diferencias respecto de libc est?ndar: acumulaci?n entera m?dulo 2^64, posici?n en prefijos parciales, ausencia de saturaci?n/errno, sintaxis decimal limitada y casos no soportados de libm. No se intenta introducir un parser nuevo. El origen sigue sujeto al contrato de memoria v?lida; la reserva protege la salida, no su lectura.

## Host y AArch64

`unit-results.json` registra 242 comandos con resultado esperado: 40 compilaciones/enlaces, 28 recorridos ordinarios, 102 inyecciones de tokens inv?lidos, 51 controles de destino UINT64_MAX del candidato y 21 fallos esperados del defecto de la base.

Cada recorrido completo ejecuta 216 llamadas; la ruta directa de libm ejecuta 84. Hay 1.248 pares candidato/base de resultados y bytes id?nticos entre las siete combinaciones de arquitectura/ruta. Cooperativo y CPU_ONLY a?aden otros 2.496 pares. En total son 4.992 llamadas ordinarias, adem?s de los controles de fallo y destino desbordado.

Los or?culos de casos son independientes del parser productivo: fijan el valor esperado y el desplazamiento consumido. Cubren entradas v?lidas, parciales, vac?as, solo espacios, sin d?gitos, signo aislado, bases 0/1/2/36, octal, prefijo hexadecimal sin d?gitos, l?mites y desbordamientos enteros, fracciones, exponente parcial, overflow/underflow FP, cero negativo, sintaxis no soportada y redondeo de strtof. Se verifican UTF-16, endptr nulo, ?ltimos ocho bytes de la ventana, destino inv?lido, salida que solapa la entrada y origen al final de la ventana sin terminador accesible.

Se comparan retorno entero, selector y bits FP, posici?n publicada y los 64 KiB completos del destino; tambi?n se conserva una p?gina centinela en guest 0 para detectar cualquier escritura con endptr nulo. Se prueban `hle_dispatch_frame`, `host_shim_hit`, el proveedor libm directo y el trampol?n AArch64 generado con HLE r?pido activado y las celdas de estas entradas vac?as. El trampol?n comprueba RAX, D0, flags, registros guest y consumo de RSP; los caminos C comprueban adem?s el selector FP expl?cito.

Los wrappers verifican rango de ocho bytes, contenido al liberar, ausencia de lock y de token anidado. Las 102 inyecciones cero/UINT64_MAX abortan antes de escribir y conservan tanto la ventana completa como la p?gina centinela. Los controles de destino UINT64_MAX comprueban por separado rechazo sin escritura, sin convertir un fallo esperado de la base en una regresi?n aceptada del candidato.

## Readback Vulkan

`vulkan-results.json` registra 200 cruces de BufferCache/VMA/lavapipe: 72 positivos con escritura, 72 negativos y 56 controles sin salida. Los cuatro patrones v?lidos/parciales/vac?os/con desbordamiento recorren los nueve nombres que publican endptr en ambas rutas. Los controles sin salida incluyen los nueve nombres con endptr nulo y atof con RSI nulo o no nulo.

Cada positivo conserva los ocho bytes del puntero y los 64 KiB completos esperados. Cada negativo pierde exactamente ocho bytes. Los 56 controles sin salida conservan la imagen completa y no adquieren ninguna reserva. Se verifica tambi?n el retorno y los bits FP despu?s de la llamada.

El banco reutiliza el backing f?sico MAP_SHARED de T37/T40 y fuerza el cruce con la copia real de `TryWriteBacking` alcanzada desde `BufferCache::ReadMemory`. La imagen GPU solo difiere del resultado esperado en los ocho bytes de endptr, invertidos con XOR 0x5a para que el negativo sea observable en todos los casos. El positivo comprueba que el escritor espera la reserva y que otro rango disjunto puede progresar. Se coteja la ventana completa despu?s de retirar la descarga y de terminar el escritor.

Ambos modos usan el mismo binario y el mismo c?digo actual. Solo el wrapper del banco omite la reserva de endptr en el negativo. No hay bypass en runtime. Se usa la ventana de banco de T37 desplazada a 0x0c000000; este resultado no sustituye la validaci?n de Horizon/NVK ni el cierre de proveedores del ELF final.

## SDK y componentes

Los doce objetos SDK ?libc, libm, fast y dispatch en cooperativo, native2 y CPU_ONLY? compilan a O2 para A78C con soft TLS. Hay referencias fuertes a acquire/release solo en native2; `sdk-isa.json` acredita cero MRS TPIDR_EL0 y cero ISA prohibida. El marco de libm es 96 B en native2, 64 B en cooperativo y 48 B en CPU_ONLY; `stack-usage.txt` conserva los datos completos.

`component-results.json` acredita B4 host/AArch64, FIOS, los dry-runs Make y los 378 controles existentes de libm en cada arquitectura. Los dry-runs incluyen `sw_libm_shims.o` y comprueban que compila su .c, sin usar un header como entrada por el nuevo prerrequisito.

## Reproducci?n y pendientes

Con salidas nuevas y QEMU libre:

```
python3 -B tests/t56_numeric_endptr/run.py /home/icasula/t56-unit-new
python3 -B tests/t56_numeric_endptr/build_vulkan.py /home/icasula/t56-vulkan-new
python3 -B tests/t56_numeric_endptr/check_sdk.py /home/icasula/t56-sdk-new
python3 -B tests/t56_numeric_endptr/check_components.py /home/icasula/t56-components-new
python3 -B tests/t56_numeric_endptr/audit.py /home/icasula/t56-audit-new
```

El banco Vulkan reutiliza artefactos externos T37/T40 en las rutas absolutas registradas. La evidencia local final est? en `/home/icasula/e1-t56-evidence/{unit-first,vulkan-release,sdk,components}`. `report.py /home/icasula/e1-t56-evidence` reproduce el paquete con esos nombres. Los manifiestos conservan hashes de fuentes, binarios/objetos y de cada fuente generada, log o buffer dentro de `evidence.tar.gz`.

No quedan escritores endptr pendientes dentro de estas nueve implementaciones. `pending-writers.json` mantiene host_writers_complete=false: quedan los valores de salida frexp/modf/sincos, formato, guards, streams/ctype, servicios/direct-memory, las dos salidas aplazadas del backend PC de audio y el cierre transitivo/as?ncrono del ELF/mapa final. No se construy? NRO ni se repiti? IME/men?; falta medir correcci?n y coste en consola.
