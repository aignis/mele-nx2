# Cobertura de puntos 5 y 5b frente al plan

Criterio de referencia: [plan original del auditor](https://github.com/aignis/mele-nx2/blob/b949ddd48e7b300d917615779a189e87fd868dbd/docs/reviews/20261124-nro10-camino-critico-1915.md), con las decisiones posteriores de responsables y #616-#618. Implementado/probado no significa revisi?n aceptada ni candidato construido. E3 mantiene selecci?n y hooks; E2 consume sin volver a seleccionar.

| Dato del plan | Productor / transporte actual | Alcance o pendiente |
| --- | --- | --- |
| Serie GC por run/submit/tick posterior al arranque | E3 getter ABI v1 y kind 14; E2 texto con build/run/tick | Probado 0..32, ausente/ocupado/v?lido/repetido. Serie de ?ltimo valor en texto; exacta por submit s?lo si traza sin p?rdidas |
| Barrido seco independiente del umbral | E3 cada 32 llamadas, incluido submit 0 | Cuenta LRU completo; age_sample_submit explicita antig?edad del dato retenido |
| Bytes y tramos de antig?edad | age_bytes[5], todos los buffers LRU | Hay bytes por edad, no distribuci?n de **s?lo limpios recientes**; ese subconjunto sigue sin productor |
| Limpios elegibles | eligible_clean_bytes/count antes de cuota, con edad/exclusiones | No duplicar ni sumar edades retenidas como muestras nuevas |
| Omitidos por motivo | seis bits: tracker GPU/rango GPU/CPU/DMA/imagen/picked | Contadores pueden solaparse; no hay motivo separado de reciente (el corte de edad sucede antes de estos candidatos) |
| Expulsados y cuota agotada | evicted_logical_bytes/count; GC_END stop_reason y GC_BEGIN max_deletions | Expulsi?n l?gica y motivo de parada; no contador acumulado nuevo de agotamientos. El lector puede derivarlo de eventos completos |
| Bytes liberados realmente | BUFFER_DESTROY marca el paso de destrucci?n VMA diferida; estad?sticas reales VMA | No se libera memoria al decidir GC/JOIN. No hay un contador de bytes f?sicos devueltos al driver por GC; un suballocation free puede conservar el bloque VkDeviceMemory |
| Bytes/uso de buffers y fusiones | BUFFER_CREATE/DESTROY, LRU, JOIN_OVERLAP y GC_BEGIN | Crecimiento/pico reconstruible con traza completa; con p?rdidas no se inventa pico exacto |
| DMA | DMA_MARK, primeras transiciones/count/bytes del buffer en kind 14, herencia JOIN | Cuenta buffers expuestos, no n?mero de pipelines uses_dma ni bytes ?nicos de direcciones; m?tricas de pipelines siguen sin productor |
| Eventos de im?genes / bytes de textura | **Sin productor de traza en esta entrega** | El filtro de solape de imagen s? interviene en GC; VMA JSON puede describir asignaciones IMAGE, pero no sustituye IMAGE_CREATE/DESTROY/uso ni bytes de TextureCache |
| VMA por heap y mayor hueco | kind 15, texto MEMORY y JSON detallado | Productor conectado; reloj backend_gpu_submit/cadencia 16 distintos de GC submit. Snapshot sobre intervalo, no estado global at?mico |
| Vulkan memory vs subasignaciones | blockCount y allocationCount VMA, l?mite f?sico maxMemoryAllocationCount | Conteo real de VkDeviceMemory **de este allocator**, no todas las asignaciones de proceso/driver; externas sin instrumentaci?n |
| Presupuesto driver | flag driver_budget_valid en JSON; VMA series no lo inventa | NVK de consola sin memory_budget; heap size/huecos/fallback no son presupuesto global |
| Petici?n fatal antes de CREATE | REQUEST/SOURCE/result E3 + fatal_fd preabierto; request_id en JSON E2 | Probado con cola llena y resultado perdido: diario/JSON preservan intento/fuentes/causa. Fallo VMA de buffer, no OOM de im?genes |
| Generaci?n de buffer, uso y destrucci?n | IDs + generation, LRU y destrucci?n diferida | No reutilizar id sin generation. E3 produce envelope_tick_ns=0; no es un timestamp medido. Submit/seq ordenan el flujo; s?lo kind 15/texto/JSON a?aden reloj real |
| Bit dedicated de BUFFER_CREATE | E3 publica dedicated=0 fijo | No se acredita si cada buffer es dedicado; VMA JSON s? separa bloques/dedicados de allocator. Ese campo de evento sigue sin productor real |
| GC configurable desde SD | Requisito de la composici?n oficial | Sin implementaci?n nueva aqu?. Primera consola GC activo, segunda equivalente GC OFF s?lo para duda concreta (#617) |

El cierre conjunto debe decidir los campos pendientes antes de declarar completos 5/5b: im?genes/TextureCache, pipelines DMA, limpios recientes/omisi?n por edad, dedicated real y alcance de liberaci?n f?sica/asignaciones externas. No se declara que todos los eventos del plan est?n implementados. La prueba GPU de contenido DMA del punto 1 aceptada por #618 es independiente de este cableado de observadores; su ventana de banco no autoriza modificar el rango BDA productivo.
