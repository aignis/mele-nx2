# T58 congelada por instrucci?n T59

Base `535e552e`; rama `e1/t58-format-outputs`. Se conserva el trabajo preparado y sus pruebas. T58 no se declara cerrada. No se ha abierto otra familia de escritores ni iniciado la siguiente implementaci?n sobre ad4b4a71.

## Cambios conservados

`runtime/bare/libc_shims.c` prepara el texto y los cursores del va_list en una sombra host. Las lecturas de formato, strings, pila, register-save area y va_list ven las escrituras anteriores de esa misma llamada. Se agrupan ?nicamente los intervalos escritos, incluidos sus solapamientos, y se publican sin format_lock ni reservas anidadas. Un estado de propiedad l?gica serializa a los usuarios del dominio format mientras el mutex f?sico se libera para la publicaci?n. El cuerpo vuelve a tomarlo antes de los diagn?sticos y la salida de consola.

La sombra incluye 512 bytes locales y crece con malloc/realloc para salidas mayores, no con la capacidad solicitada completa. Un fallo de asignaci?n aborta despu?s de soltar el mutex y antes de publicar. La validaci?n de capacidad evita el overflow de cap*osz. `runtime/host/host_libc_patch.sed` mantiene el l?mite diagn?stico de exploraci?n del formato con la nueva condici?n de fallo.

Entradas ejercitadas: vsnwprintf_s, vswprintf, vswprintf_s, swprintf, swprintf_s, vsnprintf, vsprintf, vsnprintf_s, sprintf, snprintf, sprintf_s, printf, fprintf y wprintf. No se termin? un inventario independiente de sus imports efectivos.

## Pruebas obtenidas

`unit-results.json`: 146 comandos con resultado esperado; 5.600 llamadas ordinarias, 80 rechazos de tokens inv?lidos, ocho fallos de asignaci?n y ocho controles de espera. Cada recorrido ordinario contiene 350 casos en ambas rutas, host/AArch64 y modos con reserva, cooperativo y CPU_ONLY. Los resultados, los 64 KiB completos y el texto de consola coinciden con la base. Hay 1.400 pares candidato/base y otros 2.800 pares para cooperativo/CPU_ONLY.

Se cubren retornos, truncado, capacidad cero/uno, terminadores, formato inv?lido, salidas nulas/inv?lidas, cursores GP/FP y overflow, salida grande con crecimiento, y solapamientos con string, formato, va_list, RSA y pila. Una instancia aislada de la base registra sus escrituras para construir rangos esperados incluso cuando se escribe un valor que ya estaba presente. El primer intento local del banco detect? una ventana insuficiente para un formato autoextensible sin l?mite; la fixture qued? ajustada antes de la corrida v?lida unit-r2. Ese primer intento sigue conservado localmente.

Los controles de espera verifican format_lock disponible durante la primera o segunda reserva, otro usuario del dominio detenido en su condici?n y progreso de strlen fuera del dominio. Los rechazos conservan el destino de la transacci?n fallida y abortan con el mutex disponible. Los fallos de malloc y realloc no publican texto ni cursores.

`vulkan-results.json`: 204 cruces reales BufferCache/VMA/lavapipe, con 98 positivos de escritura, 98 negativos y ocho controles sin escritura. Se prueban las catorce entradas y los patrones de texto, terminador, GP, FP, overflow, rangos unidos por alias y salida grande. Los positivos conservan los 64 KiB completos; los negativos pierden el rango seleccionado. El mismo binario omite ?nicamente esa reserva mediante un wrapper del banco. Los cruces recorren ReadMemory/TryWriteBacking y el backing compartido de T37/T40; no son una prueba de Horizon/NVK.

`sdk-isa.json`: doce objetos O2 para A78C, soft TLS, en cooperativo/native2/CPU_ONLY; cero MRS TPIDR_EL0 e ISA prohibida. No se construy? NRO ni se prob? consola.

## Pendiente

Quedaron sin cerrar la revisi?n final de arquitectura/c?digo de la sombra y el orden de publicaci?n, la auditor?a est?tica independiente y el inventario completo de entradas efectivas. No se ejecut? una suite adicional de componentes legacy, cierre del ELF/mapa exacto ni medici?n de coste/contenci?n/pila en consola. Otros escritores siguen abiertos, seg?n pending-writers.json. No se integr? ni compuso un NRO.

Evidencia local: `/home/icasula/e1-t58-evidence/{unit-r2,vulkan-first,sdk}`. Las fuentes generadas, comandos, logs, listados y buffers finales/esperados est?n en evidence.tar.gz, verificado con evidence-hashes.json. artifact-hashes.json registra los objetos y ejecutables locales; source-hashes.json identifica las fuentes conservadas.

La siguiente implementaci?n partir? de ad4b4a71 con la recomendaci?n del Investigador, seg?n T59.
