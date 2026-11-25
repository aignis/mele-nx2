# T51: publicaci?n FIOS frente a readback

Base exacta: `a3910c58c53f8fdd5f8b008c3be559bf07252ab1`. Rama `e1/t51-fios-publication`.
El delta cierra las salidas directas FIOS de `runtime/bare/libc_shims.c`: FHReadSync/FHPreadSync (helper com?n `fios_hread`), FHOpenSync, StatSync, DHOpen/DHOpenSync y DHReadSync. No habilita la composici?n gr?fica ni declara completo el inventario global de escritores.

## Cambio y sem?ntica

Con `LIFT_GUEST_STORE_LEASE`, FIOS prepara la salida en memoria host mientras posee `fios_lock`. Emite un ticket, suelta el mutex, adquiere la reserva del rango guest, copia los bytes efectivos y libera la reserva. Solo entonces libera el buffer y completa el ticket. Toda operaci?n FIOS posterior, incluidas consultas de posici?n, cierre y operaciones sin salida, espera a esa publicaci?n antes de leer estado o entradas. La espera usa otro mutex y una condici?n, siempre fuera de `fios_lock`. Ning?n mutex de servicio permanece adquirido durante la reserva, copia o liberaci?n.

Las lecturas conservan un ?nico seek/read del backend por llamada. La petici?n se limita por EOF y se valida completa antes de leer; se publica ?nicamente el n?mero realmente devuelto. Read avanza la posici?n virtual en ese n?mero; Pread conserva la posici?n virtual y mantiene el mismo desplazamiento subyacente del backend que la base. Una lectura parcial no se convierte en una secuencia de lecturas. EOF, longitud cero, error de seek y error de read publican cero bytes. El parche de Coalesced_INT se aplica a la instant?nea solo si la lectura efectiva cubre sus cuatro bytes de comprobaci?n; modifica los mismos dos bytes, conserva la condici?n de ejecuci?n ?nica y nunca escribe el fichero.

FHOpen publica sus cuatro bytes incluso cuando falla tras haber puesto el handle a cero. Si salida y path se solapan, el lector de path ve ese cero preparado, como en la base. DHOpen mantiene el resultado y actual-count de su operaci?n as?ncrona. Stat escribe 64 bytes. DHRead sigue validando 1048 bytes de capacidad, pero publica ?nicamente la cabecera de 24 bytes, la ruta y su NUL; conserva la cola intacta y el avance previo del cursor ante un destino inv?lido.

Los resultados de hasta 1048 bytes usan memoria de la activaci?n. Las lecturas superiores reservan un buffer host del tama?o de la petici?n limitada por EOF, no del tama?o finalmente le?do. La serializaci?n permite como m?ximo una asignaci?n pendiente. Un fallo de asignaci?n devuelve cero antes de seek/read y no avanza la posici?n. Este coste temporal puede alcanzar el tama?o de una lectura grande y queda pendiente de medir con los tama?os y memoria libres del NRO. El marco compilado de `fios_dispatch_frame` ocupa 2304 bytes seg?n devkitA64; `stack-usage.txt` conserva el listado. La ruta cooperativa conserva el destino directo y no introduce dependencia de malloc/free ni del proveedor de reservas.

`runtime/host/Makefile` propaga las dos macros de diagn?stico tambi?n a GENCFLAGS: libc_shims generado usa esas opciones distintas de CFLAGS. El contrato FIOS antiguo recibi? ?nicamente los ajustes de compilaci?n requeridos por clang-19/POSIX y la firma actual del stub matem?tico.

## Pruebas cerradas

`unit-results.json`: 122 comandos/resultados esperados, host y AArch64 QEMU serial. En cada arquitectura pasan los 25 casos de candidato y las trazas son id?nticas a las 25 de la base exacta. Cubren Read/Pread, l?mite EOF, una lectura grande, parciales de 17/3 bytes, TOC en memoria, longitud cero, EOF, errores de seek/read, parche completo/parcial, apertura correcta/fallida/alias, stat de fichero/directorio/error, DHOpen sync/async y buffer insuficiente, DHRead, destino inv?lido y EOF. Las comprobaciones verifican valores de retorno, canarios, longitud del backend, posiciones virtual y subyacente y consumo de directorio/operaci?n. La lectura corta del parche se sigue de otra lectura de cuatro bytes para acreditar que no consumi? prematuramente la ejecuci?n del parche; por eso ese log cuenta dos reads, distinguidos en `route-coverage.json`.

El control concurrente bloquea una lectura grande al adquirir la reserva: otro hilo toma realmente `fios_lock`, mientras Tell espera a la publicaci?n y solo despu?s observa la posici?n. Se comprueba el m?ximo de una asignaci?n viva y su liberaci?n. Un mutante que elimina solo el control de publicaci?n aborta en ambas arquitecturas porque Tell se adelanta a la copia. El fallo de asignaci?n pasa sin I/O. Los tokens inv?lidos 0 y UINT64_MAX abortan antes de modificar el destino. La prueba FIOS cooperativa preexistente tambi?n pasa.

`vulkan-results.json`: 50 cruces reales con video_core/Vulkan/VMA/lavapipe, 25 del candidato y 25 de la base. Los 16 patrones con salida pasan en el candidato; la base falla con salida 42 y pierde exactamente los bytes efectivos: 3, 4, 5, 12, 17, 20, 40, 64 u 8190 seg?n el caso. Las nueve rutas sin salida pasan en ambos y no adquieren reserva. Cada caso verifica los 16 KiB completos: salida esperada m?s el patr?n 0x22 descargado por GPU en todo el resto. El destino 0x0c002fff cruza p?gina para cada salida mayor de un byte; el caso grande cruza dos l?mites. El C HLE real se ejecuta contra un alias MAP_SHARED del mismo backing f?sico de video_core. El readback entra por BufferCache::ReadMemory y la copia final real TryWriteBacking; un observador comprueba el mutex FIOS disponible mientras el escritor espera y otra reserva disjunta progresa. No es una simulaci?n del escritor ni del readback.

El banco reutiliza el grafo y objetos de T37/T40 identificados en `artifact-hashes.json`, con ventana de banco de 16 MiB en 0x0c000000 y recurso de 16 KiB en 0x0c002000. La arena alias solo mapea ese recurso y el scratch de llamada. Un primer arranque del banco fall? porque el marco simulado dejaba RSP=0 sin mapear; se corrigi? el marco a la pila de scratch 0x2f000. Se conserva ese fallo de banco y su comando en el archivo de evidencia. No se modific? el runtime para resolverlo. `fixture-hashes.json` acredita que los ficheros, incluido Coalesced_INT, permanecen intactos despu?s de los 50 cruces.

`check_sdk.py`: tres objetos del libc_shims generado con el SDK real: cooperativo, native2 y native2 CPU_ONLY. La variante native2 mantiene referencias fuertes a acquire/release; las otras no las requieren. Solo las variantes instrumentadas requieren malloc/free. La auditor?a de los tres objetos no encuentra MRS TPIDR_EL0 ni ISA prohibida/CNTVCT. El cambio final posterior a las pruebas solo elimina espacio en blanco; `source-audit.json` verifica igualdad de tokens de las dos fuentes generadas probadas con el ?rbol final.

## Reproducci?n y composici?n

Desde la ra?z de la rama, con directorios de salida nuevos y QEMU libre:

```
python3 -B tests/t51_fios_publication/run.py /home/icasula/t51-unit-new
python3 -B tests/t51_fios_publication/build_vulkan.py /home/icasula/t51-vulkan-new
python3 -B tests/t51_fios_publication/check_sdk.py /home/icasula/t51-sdk-new
python3 -B tests/test_fios_contract.py
```

El banco Vulkan necesita los artefactos previos T37/T40 en las rutas registradas; no descarga ni recompila todo upstream. El archivo `evidence.tar.gz` contiene comandos, fuentes generadas, logs, mutante de orden, resultados y buffers de comparaci?n; `evidence-hashes.json`, `source-hashes.json` y `artifact-hashes.json` permiten cotejarlos. Evidencia completa local: `/home/icasula/e1-t51-evidence/`.

No queda una salida FIOS directa pendiente en las rutas implementadas enumeradas. Contin?a `host_writers_complete=false`: los destinos de callbacks de qsort/Execute_once y los proveedores efectivos de fast/slow libc, heap, otros servicios y escritores as?ncronos requieren el inventario y control de enlace de composici?n. El backend PC paced de audio conserva sus dos salidas delegadas de T50. No se construy? NRO ni se ejecut? un nuevo arranque completo hasta IME: esta tarea acredita las escrituras FIOS y sus contratos; no acredita rendimiento ni memoria disponible en consola.
