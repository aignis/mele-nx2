# T55: publicaci?n de cadenas y tokenizadores

Base `afb1e455fbb764ba9bc8a2647091de1b9346f6f9`; rama `e1/t55-string-writes`.

## Entradas efectivas y alcance

Se cubren `strcpy`, `strncpy`, `strcat`, `strlcpy`, `wcscpy`, `wcsncpy`, `wcscat`, `strtok_r` y `wcstok`. `route-coverage.json` enumera sus nueve entradas PLT reales, NID, s?mbolo y f?rmula del rango escrito a partir del import_map usado por T40. No hay proveedor r?pido alternativo para estas entradas: con HLE r?pido activado, una celda vac?a de la tabla cae a `host_shim_hit` y finalmente al mismo `hle_dispatch_body` que usa la llamada directa. Las entradas con shim nulo o unresolved tambi?n se resuelven por nombre en este camino; la enumeraci?n no equivale a acreditar su presencia en un ELF final de Switch.

El ?nico fichero productivo modificado es `runtime/bare/libc_shims.c`. Se reutiliza `lift_guest_write_begin/end`; las nueve funciones son reentrantes y no adquieren un lock de servicio. Las reservas se liberan antes de diagn?sticos, trazas y otros servicios. No se a?ade TLS, asignaci?n din?mica, estado global de tokenizaci?n ni otro proveedor.

## Rangos y sem?ntica

Las copias incluyen el terminador que escribe cada implementaci?n. `strncpy` y `wcsncpy` reservan el count completo e incluyen su relleno con ceros; count cero no pide reserva. `strlcpy` conserva el retorno de longitud del origen y protege solamente lo que publica, incluso para capacidad uno; capacidad cero o inv?lida no publica. Las concatenaciones protegen el sufijo que sobrescribe el terminador previo, sin reservar el prefijo. Se mantiene la representaci?n UTF-16 de dos bytes y las reglas de truncado/l?mite de ventana de los proveedores wide.

`strcpy`, `wcscpy` y las concatenaciones descubren primero el tama?o. El bucle de copia queda limitado por ese plan: un origen que crezca durante la espera no puede ampliar la escritura fuera de la reserva. Se conserva la salida parcial de `strcpy` al final de la ventana, incluido su guard; `wcscpy` sigue reservando espacio para su terminador. Un nuevo check del rango completo evita publicar un `strcat` cuyo resultado desborde la ventana. No se promete compatibilidad con el acceso inv?lido de la base en ese ?ltimo caso.

Los tokenizadores reservan uno o dos bytes para reemplazar el delimitador cuando lo encuentran; liberan esa reserva y despu?s reservan ocho bytes para publicar el cursor. La salida vac?a, el agotamiento y el token final sin delimitador publican solamente el cursor, con los mismos valores y retornos que la base. Los argumentos inv?lidos no publican. No se anidan reservas: tambi?n funciona cuando cursor y token se solapan, preservando el orden delimitador -> cursor. La continuaci?n sigue leyendo el cursor guest del llamador; no hay un cursor host compartido entre llamadas.

El contrato sigue requiriendo cadenas v?lidas y entrada estable durante la llamada. La reserva protege escrituras, no lecturas del origen ni recorridos de cadenas no terminadas. Las copias/concatenaciones con solapamiento no reciben un contrato nuevo. El preescaneo a?ade trabajo; no se ha medido su coste en consola.

## Comparaci?n y fallos en host/AArch64

`unit-results.json` contiene 247 comandos con resultado esperado: 32 compilaciones/enlaces, 20 recorridos ordinarios, 180 inyecciones de token inv?lido y 15 casos de crecimiento del origen. Cada recorrido ordinario tiene 59 llamadas de 51 casos, con retornos y los 64 KiB completos cotejados con un or?culo independiente de bytes. Las cinco combinaciones de arquitectura/ruta dan 295 pares id?nticos a la base; cooperativo y CPU_ONLY a?aden otros 590 pares de igualdad. En total se ejecutan 1.180 llamadas ordinarias.

Se prueban directamente `hle_dispatch`, el dispatcher exterior y, en AArch64, el trampol?n generado real con HLE r?pido activado y las nueve celdas vac?as. Se conserva el estado entre cinco llamadas de cada tokenizador, incluidas continuaci?n con otro delimitador, token final y dos llamadas despu?s del agotamiento. Hay casos sin delimitador, vac?os, solo delimitadores, cursor inicial nulo y cursor que solapa la entrada. Se comprueban terminadores, padding, truncado, cero, l?mites de ventana wide/narrow, desbordamiento del count wide, entradas inv?lidas y cruces de p?gina. Los or?culos y la comparaci?n de la ventana completa detectan escrituras vecinas.

Las 180 inyecciones cero/UINT64_MAX abortan antes de modificar el destino de la transacci?n fallida; se cubren tanto la reserva del delimitador como la segunda reserva del cursor. El primer cambio puede haber terminado si falla la segunda transacci?n, igual que corresponde a su orden de publicaci?n. Los wrappers comprueban que no hay lock de servicio o token anidado y que el rango y sus bytes coinciden al liberar. Los 15 casos adicionales alteran el terminador del origen al adquirir la reserva de strcpy/wcscpy/strcat: la comparaci?n completa confirma que ninguna copia crece fuera del plan.

## Readback Vulkan y SDK

`vulkan-results.json` conserva 104 cruces: 52 positivos y 52 negativos, 26 patrones en ambas rutas. Se cubre cada entrada y cada patr?n de salida: datos/terminador, padding, truncado, append vac?o/no vac?o, delimitador de uno/dos bytes y cursor con o sin token/delimitador. Cada positivo mantiene exactamente los 64 KiB esperados. Cada negativo pierde exactamente los bytes seleccionados: de uno a 16 seg?n el patr?n; el cursor pierde ocho.

El banco reutiliza video_core/VMA/lavapipe de T37/T40, su `BufferCache::ReadMemory` y la copia real de `TryWriteBacking`. El alias MAP_SHARED comparte el backing f?sico. La imagen GPU contiene el resultado esperado salvo el rango seleccionado, cuyos bytes est?n invertidos con XOR 0x5a: incluso escribir un terminador que ya era cero tiene un control negativo observable. El positivo comprueba escritor bloqueado y progreso de una reserva disjunta.

Ambos modos usan el mismo c?digo actual y el mismo binario. Solo el wrapper del banco omite la reserva seleccionada en el negativo; las dem?s reservas siguen siendo reales. En el negativo del delimitador, la copia GPU se deja terminar despu?s de esa escritura; la posterior publicaci?n del cursor puede esperar normalmente y no se elimina su protecci?n. As? se a?sla cada salida sin introducir un bypass en runtime. Se compara la ventana completa despu?s del retiro y del join del escritor. La ventana del banco es la de T37 desplazada a 0x0c000000; no sustituye Horizon/NVK.

Los nueve objetos SDK (libc, fast y dispatch en cooperativo, native2 y CPU_ONLY) compilan a O2 para A78C, soft TLS y sin atomics outline. Las referencias fuertes al proveedor solo aparecen en native2; `sdk-isa.json` acredita cero MRS TPIDR_EL0 y cero ISA prohibida. El cuerpo del dispatcher ocupa 304 B de pila y el helper del cursor, cuando no se integra, 48 B. `component-results.json` acredita B4 positivo host/AArch64, el contrato FIOS y los dry-runs Make de host y Switch sobre el c?digo final.

## Reproducci?n y pendientes

Con salidas nuevas y QEMU libre:

```
python3 -B tests/t55_string_writes/run.py /home/icasula/t55-unit-new
python3 -B tests/t55_string_writes/build_vulkan.py /home/icasula/t55-vulkan-new
python3 -B tests/t55_string_writes/check_sdk.py /home/icasula/t55-sdk-new
python3 -B tests/t55_string_writes/check_components.py /home/icasula/t55-components-new
python3 -B tests/t55_string_writes/audit.py /home/icasula/t55-audit-new
```

El banco Vulkan reutiliza artefactos externos de T37/T40 en las rutas absolutas registradas en sus comandos. Evidencia local final: `/home/icasula/e1-t55-evidence/{unit-release,vulkan-closed,sdk-closed,components-closed}`. `report.py /home/icasula/e1-t55-evidence` reproduce el paquete con esos nombres; `evidence-hashes.json` permite verificar cada fuente generada, log y buffer dentro del tar, y `artifact-hashes.json` registra los binarios/objetos locales sin incluirlos en el repositorio.

No quedan escrituras propias pendientes dentro de estas nueve entradas. `pending-writers.json` mantiene host_writers_complete=false y enumera conversiones num?ricas con endptr, formato, guards, streams/ctype, servicios/direct-memory, las dos salidas del backend PC de audio y el cierre transitivo/as?ncrono. No se construy? NRO ni se repiti? IME/men?. Faltan inventario global, ELF/mapa exactos y validaci?n y coste en Switch.
