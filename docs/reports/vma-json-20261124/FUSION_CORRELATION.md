# Correlaci?n de fusi?n fallida con VMA y diagn?stico persistido

Interfaz de datos publicada para coordinar E2/E3; pendiente de confirmaci?n y enlace del productor E3. No ampl?a el schema=1 ya probado ni presume que existan campos todav?a sin cablear. E3 conserva los hooks, el orden de creaci?n/liberaci?n y la selecci?n de v?ctimas. E2 conserva el sink y los JSON/minimos fatales; no duplica el recorrido de selecci?n.

## Identidad requerida

Una petici?n de asignaci?n necesita un request_id monot?nico por run, distinto de buffer_id, tick y sequence del sink. El productor fija antes de intentar la asignaci?n: request_id, submit, tick_ns monot?nico, origen (JoinOverlap u otro), intervalo guest, new_size y suma de bytes absorbidos. Los IDs absorbidos se relacionan con ese request_id en registros acotados; el sink cuenta cualquier p?rdida. El modo efectivo del GC y la pol?tica tienen que poder asociarse al mismo run.

- REQUEST_BEGIN debe preceder a VMA y existir incluso si la creaci?n falla. No publicar un buffer_id v?lido antes del ?xito; si a?n no existe ID de reemplazo usar ausencia expl?cita, no un ID inv?lido que pueda consumirse.
- El ?xito liga request_id a BUFFER_CREATE/new_id. JOIN_OVERLAP liga esos IDs y su suma absorbida con la cobertura final. La secuencia real de creaci?n y liberaci?n permite medir la convivencia reemplazo + absorbidos.
- El fallo liga el mismo request_id a causa/result, bytes pedidos y requisitos/alineaci?n reales cuando est?n disponibles. Persistir el m?nimo primero; a?adir JSON opcional despu?s. Llevar el identificador al m?nimo y a ME1Telemetry requiere un delta de enlace expl?cito, no queda implementado por esta nota.
- Si falla la cola binaria o el flush, conservar el request_id y el resumen acotado de fusi?n en el diagn?stico fatal independiente. No esperar al sampler para certificar el ?ltimo intento. Nunca declarar una traza sin p?rdidas si el contador indica lo contrario.

## Relojes y lectura

Usar tick_ns de armTicksToNs(armGetSystemTick()) y build/run comunes, no mezclarlo con ms de texto, ticks LRU o ID de submit. El request_id es la uni?n primaria; tick/submit/seq s?lo verifican el orden. Las estad?sticas VMA se construyen tras fallar la petici?n, pueden reflejar otros cambios concurrentes y no equivalen a un instante GPU transaccional.

El tama?o de VkBufferCreateInfo no sustituye VkMemoryRequirements. El mayor hueco dentro de VMA no es el presupuesto disponible del driver. Contar por separado bytes del reemplazo y absorbidos a?n vivos, asignaciones Vulkan y subasignaciones VMA. Mantener crecimiento sostenido y pico de fusi?n abiertos: pueden darse juntos.

## Criterio de cierre del enlace

Inyectar fallo VMA al crear el reemplazo de JoinOverlap, con absorbidos a?n vivos. Tras SIGABRT real: m?nimo con fsync, request_id id?ntico en diagn?stico/JSON/REQUEST_BEGIN, cero publicaci?n del reemplazo, IDs y bytes absorbidos decodificables, y sin p?rdidas silenciosas. Contraste negativo: sin REQUEST_BEGIN no se admite atribuci?n exacta; JSON fallido conserva el m?nimo. La composici?n final exige compilar el proveedor y consumidores juntos y verificar mapa/ELF exactos.

Pendiente de E3: confirmar el getter/cabecera por submit y c?mo entrega este contexto acotado al hook fatal. E2 conectar? los campos al sink/JSON despu?s de recibir ese commit; mientras tanto s?lo se acredita correlaci?n temporal por build/run/tick, tama?o y resultado, no una fusi?n exacta.
