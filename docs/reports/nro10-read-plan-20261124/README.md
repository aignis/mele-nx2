# Lectura del punto 8 y capacidad de descriptor BDA

Corte documental posterior a la correcci?n del auditor de las 19:15 y decisiones #616-#617. No ejecuta un NRO nuevo ni certifica el punto 1. La [nota actualizada del auditor](../../reviews/20261124-nro10-camino-critico-1915.md) se archiva byte a byte; el [plan anterior](../../reviews/20261124-nro10-camino-critico.md) se conserva. Las asignaciones y estados originales de esas notas no sustituyen el [seguimiento efectivo](../../seguimiento-multicore-gc.md).

## Banco y alcance

Para el punto 1 se acepta Vulkan real con VMA y lavapipe. La ventana limitada al banco es v?lida para la regresi?n de contenido si cubre todas las direcciones del caso y conserva las rutas productoras uses_dma, JoinOverlap y OnSubmit. Debe conservarse el control negativo de propagaci?n DMA y compararse todo el rango; aceptar la metodolog?a no convierte un ensayo pendiente en PASS. Una prueba RTX/Windows es opcional y est? fuera del camino cr?tico. El binding de rango completo del dispositivo destino se comprueba por separado.

## Comprobaci?n separada del descriptor del destino

Evidencia hist?rica recuperada el 22-nov: [sonda](ME1-UPSTREAM-CAPS-E2.txt), [mensajes de driver](ME1-UPSTREAM-CAPS-E2-driver.txt) y [manifiesto de recuperaci?n original](caps-download-manifest.json). Son copias de archivos locales ya recuperados; no se hizo una transferencia FTP nueva. Tama?o 12.428 B, SHA-256 `aa3dda67ffed834c2f23555d727bb05d5783b6a9e10e028aa52084e28cbb3b05`, igual al manifiesto.

| Dato | Evidencia | Alcance |
| --- | --- | --- |
| Identidad consultada | Switch 2 GPU (NVK model 0x808), vendor 4318, device 0, driver raw 109060098 | El log no contiene SHA del ejecutable: identificaci?n hist?rica por nombre/secuencia, no identidad criptogr?fica del candidato 10 |
| maxStorageBufferRange de destino | 4.294.967.295 B | Propiedad consultada, no binding/dispatch ejecutado |
| Tabla BDA productiva de la base | 536.870.912 B (512 MiB), 1<<(40-14) entradas de 8 B | Rango descrito en [25d46809](https://github.com/aignis/mele-nx2/commit/25d468096e6e5e96f71a379085856e22106d6127), no lectura del binding final de 10 |
| Comparaci?n de capacidad | 536.870.912 <= 4.294.967.295 | La capacidad hist?rica anunciada cubre ese rango; queda pendiente comprobar la propiedad y el VkDescriptorBufferInfo efectivos del candidato exacto |
| Banco lavapipe anterior | maxStorageBufferRange=134.217.728 B (128 MiB) | El rango completo no cabe en ese banco; #616 autoriza ?nicamente all? la ventana limitada que cubra el caso |
| Alineaci?n y cantidades | minStorageBufferOffsetAlignment=16; maxPerStageDescriptorStorageBuffers=1.048.576; maxDescriptorSetStorageBuffers=1.048.576; maxBoundDescriptorSets=32 | L?mites distintos del rango de bytes; no sustituyen maxMemoryAllocationCount=4.096 ni los contadores de VkDeviceMemory |

La sonda indica submit_executed=0 y queries_only=1. No prueba el binding productivo, la ejecuci?n DMA ni el GC. En la composici?n/ejecuci?n de 10 comprobar dispositivo/driver/build/run, propiedad consultada y tipo/offset/range/buffer_size reales; range dentro del l?mite y de los bytes del buffer, offset alineado. La ventana del banco no debe filtrarse al overlay productivo. Mantener esta comprobaci?n independiente del PASS de contenido en lavapipe y del cierre ABI final. No inferir NVK desde los l?mites de lavapipe ni al rev?s.

## Primera ejecuci?n y criterio de segunda

Primera prueba: candidato 10 con GC preventivo activo por defecto, registrando modo efectivo y pol?tica por sesi?n. Hasta pasar la cartela narrativa o fallar. Recuperar telemetr?a, fatal, OOM, traza y VMA JSON/journal con SIZE/SHA; comprobar muestras posteriores al arranque, PROFILE valid=1/frames>0 y contadores de p?rdida. Seguir la lectura t?cnica del JSON publicada por E2.

Pasar la cartela acredita el recorrido, no demuestra la causa terminal de 09 ni una mejora de rendimiento. Mantener abiertos crecimiento sostenido de cach? y pico de fusi?n: pueden coexistir. El crash previo sigue sin causa terminal demostrada a partir del log truncado. S?lo pedir una segunda ejecuci?n equivalente del mismo NRO con GC desactivado si resuelve una pregunta concreta: por ejemplo, si una regresi?n visual depende del GC o si el cambio de bytes/pico responde a su pol?tica. Registrar previamente la duda, el resultado discriminante y condiciones comparables; no exigir A/B por rutina.

## Enlace de una petici?n de fusi?n fallida

[Contrato E2 para E3](https://github.com/aignis/mele-nx2/blob/a2afe81a4a2de8d9f202380ad52a7d7d3ad546a4/docs/reports/vma-json-20261124/FUSION_CORRELATION.md). El JSON actual contiene build/run/tick_ns/tama?o/resultado, pero no un request_id de fusi?n. Hace falta un intento registrado antes de VMA, separado de BUFFER_CREATE exitoso; un fallo puede no publicar ning?n buffer_id. El mismo request_id debe unir los IDs/bytes absorbidos y el diagn?stico fatal/ME1Telemetry. Este enlace sigue pendiente de confirmaci?n y commit productor E3; no se acredita como implementado por una aproximaci?n temporal. E2 no duplica selecci?n de v?ctimas ni modifica el overlay de E3. Para cerrar: inyecci?n de OOM del reemplazo, m?nimo fsync antes de JSON/abort, intento decodificable sin ID publicado y correspondencia exacta de identidad y bytes aun con p?rdida binaria contabilizada.

El manifiesto de recuperaci?n conserva sus CRLF originales. La comprobaci?n de whitespace reconoce CR al final de l?nea para ese artefacto, sin normalizar ni alterar sus bytes.
