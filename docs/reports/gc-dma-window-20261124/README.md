# Regresión funcional de contenido DMA con ventana BDA de banco

Reanudación de [25d46809](https://github.com/aignis/mele-nx2/commit/25d468096e6e5e96f71a379085856e22106d6127)
según la decisión #616. Para revisión conjunta del punto 1 con
[40e14f6d](https://github.com/aignis/mele-nx2/commit/40e14f6dfeb5b61227a61fa3d56cd77cd5ce9a8f) y
[b976be2a](https://github.com/aignis/mele-nx2/commit/b976be2a84376948954bc1b8dc90a342c0a1bed3).
Rama `e1/gc-dma-content` sobre la entrega bloqueada previa.

Resultado: PASS del positivo y rechazo esperado del control sin propagación DMA,
con VMA/Vulkan reales e ICD lavapipe. No se modifica ni se valida aquí el rango
completo del descriptor de producción; su comprobación queda separada en consola.
No se realiza port Windows/RTX, ni se ejecuta ME1 o se produce un NRO.

## Rango efectivo y cobertura de direcciones

La única adaptación de binding se hace en la entrada de PRUEBA, después del
BindResources productivo y antes de Pipeline::BindResources/Vulkan. No se cambia
el cuerpo productivo de BindBuffers, la tabla o su tamaño de asignación.

| Magnitud | Rango / valor |
|---|---|
| Descriptor de la tabla BDA | offset 0, longitud 65536 B (64 KiB) |
| Tabla VMA backing, sin reducir | 536870912 B (512 MiB) |
| Límite maxStorageBufferRange medido | 134217728 B (128 MiB) |
| Entradas BDA cubiertas | [0, 8192), de 8 B cada una |
| Página guest por entrada | 16384 B (14 bits) |
| Cobertura guest de la ventana | [0x00000000, 0x08000000), 128 MiB |
| Arena completa del caso | [0x04000000, 0x04800000), 8 MiB |
| Reemplazo fusionado | [0x04000000, 0x04020000), 128 KiB |
| Interior escrito por GPU | [0x04008000, 0x04018000), 64 KiB |
| Control limpio posterior | [0x04040000, 0x04050000), 64 KiB |

Todos los intervalos son semiabiertos. Las entradas necesarias para la arena
completa son [4096,4608), bytes [32768,36864) de la tabla, dentro del descriptor
[0,65536). El shader del caso usa las cuatro páginas [4098,4102), y escribe
16384 palabras de 4 B: desde 0x04008000 hasta la palabra 0x04017ffc inclusive.
El prefijo y sufijo también están dentro de la misma arena. Las copias a readback
usan handles físicos Vulkan, no direcciones guest adicionales en la tabla.

`tests/t8_gc_dma_window.h` comparte todos los tamaños y direcciones entre el test y
la entrada. static_assert comprueba cobertura de arena, encaje de rangos y tamaño
entero de grupos de 64 invocaciones. La entrada comprueba en runtime el límite del
dispositivo, que el descriptor original apuntaba a la tabla real completa con
offset 0, que set_writes apunta al buffer_info que se modifica y que se ajusta
exactamente UN descriptor. T8_DMA_WINDOW registra el rango realmente enviado.
La receta exige que cubra arena y shader y que respete el límite del dispositivo.

## Camino productivo conservado

1. ObtainBuffer obtiene el interior limpio de 64 KiB con el patrón guest inicial.
   Una lectura sincronizada comprueba el contenido inicial completo.
2. ComputePipeline es el productivo. Shader::Info es una fixture explícita con
   uses_dma=true y recursos Flatbuf/BdaPagetable/FaultBuffer; no se afirma
   traducción GCN ni ejecución del colector de información del recompiler.
3. La entrada llama al Rasterizer::BindResources REAL dentro del ScopedPrepareGuard
   REAL. Se ejecuta su rama uses_dma, SynchronizeBuffersInRange y la marca real
   dma_exposed. El test no escribe esa marca ni llama al sincronizador para fingir
   la ruta. Solo después se recorta la cola no usada del descriptor BDA.
4. El Pipeline productivo bindea los descriptores y se ejecuta el shader GLSL
   compilado por el Vulkan::Compile productivo. Escribe otro patrón mediante la
   tabla BDA real y direcciones físicas GPU.
5. read_gpu copia a un Buffer Download real, con barreras, Scheduler::Finish y
   vmaInvalidateAllocation. Compara todos los bytes antes de fusionar, sin escribir
   el guest ni marcar el tracker GPU del buffer. Se verifica que el guest sigue
   obsoleto y que el buffer fue marcado por el productor.
6. ObtainBuffer mayor provoca JoinOverlap REAL y crea otro ID. Se comparan los
   128 KiB del reemplazo antes del GC. Un buffer limpio de control se crea después
   de la producción DMA, por lo que no hereda exposición.
7. Rasterizer::OnSubmit REAL fuerza el GC (T8_FORCE_BUFFER_GC=1). El control limpio
   se expulsa; el reemplazo debe sobrevivir. Se comparan por completo prefijo de
   32 KiB, interior de 64 KiB y sufijo de 32 KiB.

Los cuerpos productivos de la rama activa del Rasterizer son byteidénticos al
banco anterior salvo la entrada añadida. buffer_cache.cpp, buffer.cpp y
texture_cache.cpp también son byteidénticos al banco 40e14f6d anterior. La
propagación productiva permanece intacta en el positivo. window-provenance.json
registra esta comprobación y el pin de los 395 objetos y 121 archivos heredados.
No se tocan overlays de E3, integration/me1, corpus o artefactos de consola.

## Resultados ejecutados

Dispositivo: llvmpipe (LLVM 20.1.2, 256 bits), ICD lvp_icd.json, driver raw
104865800, API raw 4211006. El preflight histórico de ese driver identifica
Mesa 25.2.8-0ubuntu0.24.04.5. Validación Vulkan activada en ambos procesos.

| Comprobación | Positivo | Sin propagación DMA |
|---|---|---|
| GPU antes de fusionar: bytes comparados | 65536 | 65536 |
| Diferencias con patrón GPU esperado | 0 | 0 |
| Diferencias GPU frente a guest obsoleto | 65152 | 65152 |
| Marca puesta por productor uses_dma | 1 | 1 |
| Reemplazo antes del GC: 131072 B comparados | 0 diferencias | 0 diferencias |
| Marca heredada / supervivencia tras OnSubmit | 1 / 1 | 0 / 0 |
| Prefijo 32768 B tras GC | 0 diferencias | 0 diferencias |
| Interior DMA 65536 B tras GC | 0 diferencias | 65152 diferencias |
| Sufijo 32768 B tras GC | 0 diferencias | 0 diferencias |
| EXIT | 0, PASS | 1, aserción esperada |

El negativo solo retira la asignación de dma_exposed en JoinOverlap; se conserva
el productor, shader, ventana, copias, GC y comparación. Se deja que el test
reconstruya desde el guest obsoleto tras la expulsión: falla por pérdida de contenido
real además de por supervivencia/marca. Los bytes que difieren son exactamente los
65152 que distinguían ambos patrones antes del JoinOverlap. No se basa en poner
una marca artificial ni en provocar un fallo por otro motivo.

Cero VUID nuevos en ambos procesos. Persiste únicamente el conocido
VUID-VkDeviceCreateInfo-pNext-pNext del pNext de la inicialización existente; no se
proclama cero errores totales de validación. Los logs completos se conservan aquí.

## Comandos, artefactos y límites

```sh
python3 -m py_compile scripts/t8_gc_dma_content.py
python3 scripts/t8_gc_dma_content.py /home/icasula/e1-gc-dma-content-20261124 --resume
# Un banco nuevo requiere el banco ABI anterior fijado, igual que 25d46809:
python3 scripts/t8_gc_dma_content.py <directorio-ext4-nuevo>
```

Los dos primeros comandos se ejecutaron con EXIT=0. De los 28 objetos del banco se
reutilizaron 26 por firma y se recompilaron rasterizer y test con la geometría
compartida; el TU negativo se compiló aparte. No cambió el layout del header
productivo ni los flags de los objetos reutilizados. La receta --resume actualiza
solo la entrada de prueba anterior y conserva el resto de la rama activa. Para
ambas fuentes compiladas se incluye el hash del header de geometría en la firma.
Los cinco comandos finales de enlace/negativo/ejecución están en commands.json;
compile-results.json contiene los comandos y hashes de los 28 objetos.

Banco: `/home/icasula/e1-gc-dma-content-20261124`.
ELF positivo `native/positive`, SHA256
`f2753bc2d8a9463d73ffebee554f2ea1e9d8c80cd182429d644e5ba22e9098b0`.
ELF negativo `native/no-dma-propagation`, SHA256
`71f81eb3a520454607ac514d4d15601bde426a40c44ee758785fcd0e3c25e271`.
Los ELF de la entrega bloqueada se preservaron como native/pre-window-25d46809-*
antes de reconstruir; su informe histórico no se altera. Mapas y objetos grandes
permanecen en ext4. Comandos, resultados, deltas y hashes pequeños se versionan aquí.

Este resultado cubre la regresión de contenido del banco aceptado por #616. El
rango completo del descriptor productivo sigue requiriendo comprobación separada
en consola; no se presenta esta ventana como validación de ese rango, de RTX o de
un recorrido ME1. Pendiente revisión conjunta del punto 1 con 40e14f6d y b976be2a.
Sin jobs propios activos. PROGRESS.md actualizado.
