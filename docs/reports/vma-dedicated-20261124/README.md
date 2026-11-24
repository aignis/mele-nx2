# Fuente VMA del indicador dedicado: evidencia preparatoria E2

Se conserva [bc421788](https://github.com/aignis/mele-nx2/commit/bc4217888348602681bc43aab39470e832bee4e3) como base de las series conectadas. Esta entrega verifica la fuente VMA, sin editar hooks de cach? ni el ABI/decoder de campos a?n pendientes de E3. No es la matriz final ni solicita revisi?n parcial de 5/5b: faltan contrato/commit de E3 y contraste de sus eventos con una liberaci?n diferida real por GC.

## Fuente comprobada

`vmaGetAllocationInfo2(allocator, allocation, &info).dedicatedMemory`, con una asignaci?n v?lida y todav?a viva, es la fuente. `flags_requested`, offset y comparaci?n de tama?os no permiten inferirla. En el header VMA fijado, VmaAllocationInfo2 est? en la l?nea 1469 y la funci?n p?blica en 2100; la implementaci?n distingue ALLOCATION_TYPE_BLOCK/DEDICATED. Es una consulta, no modifica pol?tica ni reserva memoria GPU nueva. La consulta debe preceder a liberar el VmaAllocation.

## VMA real y lavapipe

| Caso | Resultado observado | Control |
| --- | --- | --- |
| Dos subasignaciones de 32 KiB en pool de 64 KiB | dedicatedMemory=0; un mismo VkDeviceMemory, dos VmaAllocation | Los callbacks registran una asignaci?n Vulkan |
| Liberar esas dos subasignaciones | allocationCount=0, blockCount=1; sin callback de free | El pool retiene el bloque; expulsi?n l?gica no significa liberaci?n de VkDeviceMemory |
| Subasignaci?n que ocupa 64 KiB completos, offset=0 | dedicatedMemory=0 aunque blockSize==allocationInfo.size | Control negativo contra inferencia por tama?o/offset |
| Forzar dedicated para 32 KiB | dedicatedMemory=1 y un VkDeviceMemory independiente | Su destrucci?n a?ade exactamente un callback de free |
| 8 MiB con flags_requested=0 | dedicatedMemory=1 por decisi?n autom?tica de VMA | Control negativo contra inferencia por flag solicitado |
| Destruir recursos, pool y allocator | Tres callbacks allocate y tres free; cero vivos | blockCount observado coincide con callbacks vivos durante todo el ensayo |

Se configura preferredLargeHeapBlockSize=1 MiB y un pool limitado ?nicamente en el ensayo para producir controles reproducibles. No cambia configuraci?n productiva. Los callbacks son VmaDeviceMemoryCallbacks reales; distinguen VkDeviceMemory de las subasignaciones. Los handles pueden reutilizarse tras free, por lo que una traza debe conservar su orden/generaci?n. Estos callbacks s?lo se instalan en el probe, no sustituyen callbacks del candidato.

[Resultado O2/ASan/UBSan](result.json), [log O2](O2-run.log), [log instrumentado](asan-ubsan-run.log) y [comandos](commands.json). Driver: llvmpipe LLVM 20.1.2, loader con ICD lavapipe expl?cito. Se crean dispositivo/buffers/memoria reales, sin draw, dispatch ni guest; no acredita contenido DMA o NVK. Sin NDEBUG en el ensayo. El objeto de consulta devkitA64 O2 requiere el s?mbolo real vmaGetAllocationInfo2 y la auditor?a registra 0 MRS TPIDR_EL0 y cero otras instrucciones prohibidas; no es biblioteca/NRO ni cierre ABI del candidato.

## Coordinaci?n y due?os antes del siguiente delta

Propuesta enviada al orquestador para confirmaci?n con E3: E3 es el ?nico due?o de hooks de cach?/generadores de buffer_cache, texture_cache, rasterizer y Buffer; publica la cabecera/esquema de sus campos, unidades y momento de captura. E2 es due?o de recepci?n/decoder/sink/series y verifica contra VMA. No se ha editado la recepci?n del delta no recibido. La confirmaci?n y el commit/cabecera siguen pendientes.

Condiciones del contrato: dedicated de la consulta real, no flag; separar allocation_bytes/block_bytes y bytes de subasignaciones destruidas de callbacks VkDeviceMemory liberados; recoger estado antes de invalidar el objeto; no alterar silenciosamente los 192 B de ABI v1; IDs/generaciones y reloj/submit expl?citos. E2 incorporar? el delta tras confirmaci?n y contrastar? eventos/series con asignaciones y frees observados, incluida una destrucci?n que el GC difiera realmente. Una cola diferida simulada en este probe no sustituir?a esa comprobaci?n, por lo que no se presenta como realizada.

La [cobertura anterior](../gc-series-binding-20261124/COVERAGE.md) conserva expl?citos los campos sin productor. La matriz final se publicar? sobre el delta E3 acordado para una sola revisi?n conjunta de 5/5b.

```sh
python3 scripts/test_vma_dedicated.py out/vma-dedicated-verified-20261124-published
```

El directorio de salida debe ser nuevo; los binarios/headers de soporte quedan en ext4. Fuentes y artefactos fijados en [hashes](artifacts.sha256).
