# T53: escrituras propias de qsort y Execute_once

Base `4557129f9b83a6af5991dfcbc6e8663e7b3b8551`; rama `e1/t53-callback-writes`. El ?nico fichero de runtime modificado es `runtime/bare/libc_shims.c`. Se cierran los intercambios de qsort y las publicaciones del flag de std::_Execute_once, sin conservar un lock o una reserva de escritura al entrar al comparador/callback guest.

## Implementaci?n

Cada QSWAP usa una ?nica reserva que cubre desde el principio del elemento menor hasta el final del elemento mayor. Protege ambas mitades del intercambio sin adquirir reservas anidadas. Puede incluir el espacio entre elementos separados; termina inmediatamente despu?s del bucle y antes del siguiente QCMP. Se conservan heapsort, la secuencia de comparaciones, el retorno cero y las comprobaciones originales de longitud, tama?o, desbordamiento y l?mites. No hay snapshot ni asignaci?n temporal. El compilador SDK registra 48 bytes de marco para el helper del intercambio.

Con LIFT_GUEST_STORE_LEASE, Execute_once conserva una marca l?gica de propiedad en memoria host mientras publica el progreso, ejecuta el callback y publica su resultado. Es un nodo de 16 bytes de la activaci?n, enlazado bajo sync_lock: sin tabla de capacidad fija ni malloc. Ning?n lock acompa?a a la adquisici?n de la reserva; la lista se consulta/modifica antes de adquirir o despu?s de liberar. La marca se retira despu?s de completar la publicaci?n, tambi?n cuando el callback devuelve cero o no existe.

Se valida el flag de ocho bytes como antes y se reservan sus dos primeros bytes para cada transacci?n. Primero se observa completado/progreso y, si procede, se publica flag[1]=1. Se libera la reserva antes del lookup y callback guest. Despu?s se vuelve a reservar para publicar flag[0]=1 solo si el uint32 del retorno es distinto de cero y para limpiar flag[1]. El resto de bytes permanece intacto. Los caminos ya inicializado, funci?n ausente, resultado cero y reintento conservan los retornos de la base. Sin instrumentaci?n permanece el protocolo anterior con sync_lock.

La marca host es necesaria porque flag[1] puede ser sobrescrito por un readback mientras el callback se ejecuta sin reserva. El otro ejecutor espera por la marca de la activaci?n y no toma esa sobrescritura como permiso para ejecutar el callback otra vez. La propiedad host es temporal; no sustituye el flag guest por una cach? permanente de resultados. La reentrada sobre otro flag est? probada; no se cambia el comportamiento de la recursi?n sobre el mismo flag.

## Pruebas de contrato

`unit-results.json` contiene 120 comandos con su resultado esperado. Host y AArch64 recorren 23 casos ordinarios del candidato y de la base: 46 pares de trazas completas id?nticas. La ordenaci?n verifica claves, permutaci?n y bytes; incluye dos elementos, intercambio separado, registros de 128 bytes, nueve elementos, duplicados, comparador reentrante, cero/un elemento, tama?o cero, comparador ausente, rango inv?lido y desbordamiento. El comparador reentrante llama a memset, a un servicio con su propio mutex y a otro qsort, sin reserva ni lock al entrar.

Execute_once cubre retornos cero, uno, dos, UINT64_MAX y un uint64 cuyo uint32 es cero; reentrada a memset y a Execute_once con otro flag; flag previamente inicializado conservando su byte de progreso y padding; funci?n ausente; rango inv?lido; fallo seguido de ?xito y llamadas repetidas. Dos pthreads reales comparten el flag: el primero queda dentro del callback, el segundo demuestra que espera, ambos retornan uno y el callback se ejecuta una vez.

Un caso adicional borra flag[1] mientras el callback est? detenido y luego arranca al segundo hilo. En ambas arquitecturas el candidato ejecuta una vez; la base ejecuta dos veces y termina con el negativo esperado 42. Esto distingue la propiedad host de una reserva limitada a la escritura del byte. Veinte inyecciones de tokens inv?lidos (cero/UINT64_MAX) cubren intercambio, primera publicaci?n y publicaci?n final para callbacks verdaderos y falsos; todas abortan antes de modificar el destino de esa transacci?n. No hubo QEMU simult?neos.

La prueba AArch64 usa `runtime/bare/guest_call.S`, el contexto TLS productivo y `lift_guest_store.c`. La escritura de la direcci?n de retorno guest ejecuta el cuerpo exacto del thunk _lift_guest_store_2a65a67f6f923e5d del corpus aceptado T40, con hashes de origen y extracci?n en `source-audit.json`. Los destinos son funciones sint?ticas con ABI guest que llaman al verificador y retornan mediante x19/RSP guest. Es el puente real con objetivos de litmus, no una ejecuci?n del comparador del juego. En host se usa un adaptador C del mismo callback. Cada entrada al verificador y cada yield afirma profundidad de locks cero y ausencia de token vivo. Un wrapper rechaza cualquier mutex adquirido por el escritor con token vivo.

`mode-results.json` contiene 48 comandos: dos compilaciones y los mismos 23 casos ordinarios AArch64 en cooperativo y CPU_ONLY, con trazas id?nticas a native2. Los tres objetos de libc_shims generados con devkitA64 (cooperativo, native2 y CPU_ONLY) pasan la compilaci?n y auditor?a ISA/TLS. Native2 conserva referencias fuertes al proveedor, ausentes en los otros modos; cero MRS TPIDR_EL0 y cero instrucciones prohibidas/CNTVCT. `stack-usage.txt` conserva el listado: el dispatcher mantiene 544 bytes de marco. Tambi?n pasa el contrato FIOS anterior.

## Readback Vulkan

`vulkan-results.json` contiene doce cruces con el video_core/VMA/lavapipe real: seis candidatos correctos y seis controles de la base con resultado 42. Los intercambios de dos registros de 16 bytes, tres registros separados y dos de 128 bytes pierden respectivamente 26, 26 y 250 bytes en la base. Las tres fases del flag pierden uno, dos y un byte: progreso, finalizaci?n verdadera y limpieza tras retorno cero. Los bytes iguales entre origen y resultado no se cuentan como p?rdida.

El banco usa el alias MAP_SHARED del backing f?sico de video_core, un recurso de 16 KiB en 0x0c002000 y destino 0x0c002fff, dentro de una ventana de banco de 16 MiB. La reserva del flag cruza p?gina; los intercambios cubren todos sus fragmentos. Se fuerza la llegada concurrente del escritor mientras la copia real TryWriteBacking de BufferCache::ReadMemory est? detenida. El escritor del candidato espera a esa copia; otra reserva disjunta progresa. CPU y GPU contienen los mismos registros iniciales en las pruebas de qsort, conservando la validez del comparador previo al intercambio.

La fase de progreso toma la imagen despu?s del readback mientras el callback sigue detenido, antes de que retorne cero y limpie el flag. En ese caso final.bin es esa imagen intermedia deliberada, no el estado tras el retorno. Para las otras dos fases, el callback llega antes a una puerta de prueba sin lock/reserva y retorna cuando entra la descarga: la publicaci?n final compite con el readback. Los seis casos comparan los 16 KiB completos con una expectativa independiente, incluidos todos los bytes fuera de la salida. Los retornos del candidato y base coinciden. Se comprueba que el callback no conserva una reserva ni un lock en ninguna puerta.

La primera instrumentaci?n del banco rechaz? una reserva disjunta de la propia descarga: aplicaba al productor GPU la comprobaci?n dise?ada para el escritor HLE. Se acot? ese wrapper al escritor; el runtime no cambi? para resolverlo. Se conservan el log, comando y banco iniciales. Los objetos upstream reutilizados de T37/T40 y las identidades de los binarios constan en `artifact-hashes.json`. El banco acredita la entrada s?ncrona de readback, no una nueva prueba de descargas diferidas, Horizon o rendimiento del men?.

## Reproducci?n y l?mites

Con directorios de salida nuevos y QEMU libre:

```
python3 -B tests/t53_callback_writes/run.py /home/icasula/t53-unit-new
python3 -B tests/t53_callback_writes/check_modes.py /home/icasula/t53-modes-new /home/icasula/t53-unit-new
python3 -B tests/t53_callback_writes/build_vulkan.py /home/icasula/t53-vulkan-new
python3 -B tests/t53_callback_writes/check_sdk.py /home/icasula/t53-sdk-new
```

El banco Vulkan y el thunk de retorno necesitan los artefactos T37/T40 en las rutas registradas. El banco host habilita qsort mediante ME1_QSORT_TEST; en la base solo se adapta esa condici?n de compilaci?n para ejecutar el mismo cuerpo en x86, sin modificar el algoritmo. `evidence.tar.gz` contiene fuentes generadas, comandos, logs, thunk, buffers de comparaci?n y listados SDK. `source-hashes.json`, `evidence-hashes.json` y `artifact-hashes.json` permiten cotejarlos. Evidencia completa local: `/home/icasula/e1-t53-evidence/`.

No quedan escrituras propias pendientes en los dos caminos asignados. Sigue host_writers_complete=false: otras salidas directas de strings/formato/guards/servicios, heap, shims generados y escritores as?ncronos requieren su cierre. Las escrituras transitivas de callbacks fuera del corpus instrumentado o a trav?s de HLE a?n abiertas tampoco se declaran certificadas. El ELF/mapa final de Switch sigue pendiente de composici?n y verificaci?n por E2. No se construy? NRO ni se repiti? el arranque completo hasta IME.
