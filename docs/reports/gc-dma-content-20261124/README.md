# Primer bloqueo reproducible del ensayo de contenido DMA

Continuación aislada de [b976be2a](https://github.com/aignis/mele-nx2/commit/b976be2a84376948954bc1b8dc90a342c0a1bed3)
sobre el overlay [40e14f6d](https://github.com/aignis/mele-nx2/commit/40e14f6d).
Rama `e1/gc-dma-content`. No se modifica ningún overlay de E3, integration/me1,
corpus, NRO, prueba existente ni árbol Windows del proyecto.

Resultado: BLOQUEADO en el preflight del descriptor BDA de la ruta productora.
Los ejecutables positivo y negativo compilan y enlazan con los componentes reales;
el positivo ejecutado se detiene antes de la escritura DMA. **No está validada la
sensibilidad del ensayo ni la conservación de contenido DMA.** No se afirma una
prueba RTX o del arena Windows. Las dos regresiones anteriores siguen conservadas
en el commit base; esta entrega no amplía sus PASS.

## Bloqueo medido en lavapipe

| Dato | Valor actual |
|---|---|
| Dispositivo | llvmpipe (LLVM 20.1.2, 256 bits) |
| Driver | Mesa 25.2.8-0ubuntu0.24.04.5 (LLVM 20.1.2) |
| driverVersion raw | 104865800 |
| apiVersion raw | 4211006 |
| maxStorageBufferRange | 134217728 B (128 MiB) |
| BDA_PAGETABLE_SIZE productivo | 536870912 B (512 MiB) |
| Fallo del ejecutable | productive full BDA descriptor exceeds maxStorageBufferRange |
| EXIT ejecutable / receta | 1 / 2 (BLOCKED) |
| VUID nuevos | 0; solo el preexistente VUID-VkDeviceCreateInfo-pNext-pNext |

La consulta a las propiedades usa el ICD `/usr/share/vulkan/icd.d/lvp_icd.json`
explícitamente. El preflight mínimo y el ejecutable renderer completo coinciden.
Las cuatro extensiones obligatorias del Instance (swapchain, push_descriptor,
vertex_attribute_divisor, robustness2) y shaderInt64, BDA, timelineSemaphore,
synchronization2, dynamicRendering y los tres bits robustness2 están presentes.
El límite de rango es el bloqueo; no es ausencia de BDA ni sparseResidencyBuffer.

Ruta exacta de la dependencia:

1. BufferCache::CACHING_PAGEBITS=14 y CACHING_NUMPAGES=1<<(40-14).
2. BDA_PAGETABLE_SIZE=CACHING_NUMPAGES*sizeof(vk::DeviceAddress)=512 MiB.
3. Rasterizer::BindBuffers, caso Shader::BufferType::BdaPagetable, forma
   VkDescriptorBufferInfo con offset=0 y range=bda_buffer->SizeBytes(), es decir la
   tabla completa. El tamaño del descriptor excede el maxStorageBufferRange medido.
4. El test para ANTES de intentar ese binding/dispatch inválido. Por eso no hay un
   VUID nuevo de descriptor: se acredita el incumplimiento por la propiedad y el
   rango productivo, no ejecutando comportamiento indefinido.

Los bancos anteriores que llamaban directamente a SynchronizeBuffersInRange no
creaban este descriptor y no podían detectar este límite. No se extrapola la
propiedad de lavapipe a NVK/Switch o a RTX, aún no consultada en este ensayo.

## Caso preparado, aún sin ejecutar tras el preflight

Ficheros propios: tests/t8_gc_dma_content.cpp, t8_gc_dma_entry.inc,
t8_gc_dma_write_glsl.inc y t8_gc_dma_vk_query.cpp; receta
scripts/t8_gc_dma_content.py.

- Inicializa 128 KiB guest con patrón dependiente del offset. Obtiene el buffer
  interior de 64 KiB, dejando prefijo y sufijo de 32 KiB.
- Construye un ComputePipeline productivo y GLSL de prueba con escritura física BDA.
  Los metadatos Shader::Info del shader de prueba declaran uses_dma=true y las tres
  clases especiales Flatbuf/BdaPagetable/FaultBuffer. Son metadatos sintéticos
  explícitos; no se afirma traducción GCN ni ejecución del colector del recompiler.
- La entrada local friend solo permite llamar a BindResources productivo, bindear
  el Pipeline real y hacer dispatch dentro del ScopedPrepareGuard real. La marca
  dma_exposed se debe producir en la ruta uses_dma real, nunca se escribe desde el
  test ni se llama directamente a SynchronizeBuffersInRange para simularla.
- Lectura GPU sincronizada por copia a Buffer Download/VMA y barreras; compara los
  64 KiB con el patrón escrito y acredita diferencia frente al guest. No actualiza
  el guest, por lo que su contenido sigue siendo testigo de reconstrucción errónea.
- Fuerza ObtainBuffer mayor para provocar JoinOverlap; compara 128 KiB antes del GC.
  Crea un control limpio posterior a la ruta DMA y fuerza GC con OnSubmit real.
  Comprueba supervivencia y compara prefijo 32 KiB, interior 64 KiB y sufijo 32 KiB.
- Negativo: retira solo la propagación new_buffer.dma_exposed |= overlap.dma_exposed.
  El test continúa tras una expulsión para reconstruir desde el guest obsoleto y
  detectar también pérdida de bytes, además de supervivencia/marca.

Este protocolo está compilado, pero sus pasos GPU y su negativo NO han alcanzado
la ejecución. El shader GLSL tampoco ha pasado aún la compilación en runtime.
El negativo solo está compilado/enlazado; no se presenta su sensibilidad como PASS.

La entrada friend se añade únicamente al header generado de prueba. Se reconstruyen
los 28 TUs del banco anterior (cierre de 25 consumidores + tres custom), incluidos
los consumidores de Rasterizer. El positivo y el negativo comparten los restantes
objetos y solo difieren en el TU buffer_cache.cpp con el delta publicado. Los
archivos heredados del banco ABI cerrado permanecen read-only. Compilaciones,
comandos y hashes están archivados; no se afirma cierre ABI de un NRO.

## Comprobación ejecutada y reproducción

Desde el worktree WSL:

```sh
python3 -m py_compile scripts/t8_gc_dma_content.py
python3 scripts/t8_gc_dma_content.py <nuevo-directorio-ext4>
# Ejecutado en el banco ya construido, devuelve 2 / BLOCKED:
python3 scripts/t8_gc_dma_content.py /home/icasula/e1-gc-dma-content-20261124 --run-only
# Preflight mínimo compartido Linux/Windows; ejecutado en Linux, devuelve 1:
clang++-19 -std=c++23 -O2 tests/t8_gc_dma_vk_query.cpp -lvulkan -o /home/icasula/e1-gc-dma-content-20261124/query
VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json /home/icasula/e1-gc-dma-content-20261124/query
```

El build se completó con --resume de 27 objetos previamente compilados y el test
corregido por orden de includes (VMA debe incluirse tras los headers Vulkan HPP).
No cambiaron los flags de esos 27 objetos. El controlador de estado BLOCKED se
comprobó por subprocess: EXIT=2, separado del EXIT=1 del ejecutable.

Banco: `/home/icasula/e1-gc-dma-content-20261124`.
ELF completo: `native/positive`, 102188536 B.
Negativo compilado: `native/no-dma-propagation`, 102188408 B.
Preflight mínimo Linux: `query`. SHA-256 de cada binario en manifest.json.
Logs y datos pequeños se conservan aquí; mapas, objetos y ELF permanecen en ext4.
No hay jobs propios activos.

## Windows / RTX: preparación y rechazo de ejecución

Se localizó y leyó el toolchain del banco Windows f952:
`out/e3-windows-f952-d00-20261124/build_f952_d00.ps1` y sus build-args, junto al banco
`out/e3-windows-bank-20261124-0645`. Usa clang++.exe de LLVM, -fms-runtime-lib=dll,
VulkanSDK 1.4.363.0 y Windows SDK 10.0.26100.0. No se modifican esos bancos.

Se preparó scripts/t8_gc_dma_windows_preflight.ps1 para compilar EXACTAMENTE la
misma consulta de requisitos y ejecutarla en el loader Windows. La llamada a crear
el scratch propio, compilar y ejecutar esa consulta fue rechazada ANTES de crear
el proceso por el control de aprobación: `CreateProcess rejected: rejected by user`.
La herramienta no aporta motivo adicional. No se reintentó mediante otro shell,
WSL interop o ruta alternativa. El registro está en windows-approval-rejection.json.

No se ha producido un ejecutable Windows nuevo ni consultado RTX en este ensayo.
La identificación RTX de #615 y sus bancos previos es evidencia histórica, no un
resultado nuevo de este caso. No se han enlazado aún los componentes GC en Windows
ni validado su ruta de arena. No se ejecutará el ensayo Windows como si ya hubiese
pasado la sensibilidad lavapipe.

## Decisión necesaria para continuar

E3/Orquestador debe elegir: corregir el rango/contrato del descriptor BDA productivo,
o admitir una ventana de descriptor limitada a las páginas de la arena SOLO en el
banco, declarando que esa parte deja de probar el binding productivo sin cambios.
No se ha aplicado silenciosamente un clamp ni modificado el overlay de E3. Después
se podrá validar el positivo/negativo y retomar la consulta Windows autorizada.
