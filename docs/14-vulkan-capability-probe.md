# P-C4 — Sondeo de capacidades Vulkan para preparar E3

**Responsable: Codex.** Fecha: 2026-11-17. Implementado y validado en Windows, independiente de la depuración CPU de DeepSeek.

## Entrega

- `renderer/probe/vulkan_probe.c`: programa C11 sin ventana, crea una instancia Vulkan y consulta dispositivos físicos. No crea dispositivo lógico, superficie, swapchain ni ejecuta código del juego.
- `renderer/probe/CMakeLists.txt` y `README.md`: build y uso.
- `scripts/build-vulkan-probe.ps1`: build Windows con clang y SDK ya instalados; no descarga componentes.
- `renderer/probe/verify_report.py`: contraste independiente con el JSON de Profiles producido por `vulkaninfo`; opcionalmente compara los heaps con su salida de texto.
- Resultados en **`out/codex-vulkan/`**, incluida la referencia independiente del SDK.

El aviso sobre P-C3 terminado y las nuevas reservas de P-C4 se ha enviado directamente a DeepSeek en Harness. Sus áreas `runtime/bare`, lifter, shims y herramientas propias permanecen intactas.

## Qué consulta

Identidad/API/driver del dispositivo, límites de render targets e imágenes, memoria por heap, colas graphics/compute/transfer y timestamps, lista de extensiones y 16 campos de features. Entre ellos: timeline semaphores; capacidades concretas de descriptor indexing (no se reducen a un único booleano); robust buffer access; BC; queries de oclusión/estadísticas; sampler YCbCr.

Formatos: RGBA8, BC1/BC3/BC7 UNORM y SRGB, D16, D24S8 y D32. Se conservan flags de tiling/uso y se exponen bits de sampled image, color attachment y depth/stencil. Si no procede consultar una feature de extensión, su valor es `null`. Una enumeración incompleta se reintenta; los errores devuelven un resultado explícito.

Las consultas usan la API estándar y estructuras extensibles documentadas por Khronos: [vkGetPhysicalDeviceFeatures2](https://docs.vulkan.org/refpages/latest/refpages/source/vkGetPhysicalDeviceFeatures2.html), [VkPhysicalDeviceTimelineSemaphoreFeatures](https://docs.vulkan.org/refpages/latest/refpages/source/VkPhysicalDeviceTimelineSemaphoreFeatures.html). Consultar soporte no habilita features de un dispositivo lógico ni prueba una carga de renderizado.

## Resultado medido en este PC

| Campo | Medición |
|---|---|
| GPU | NVIDIA GeForce RTX 2080 Ti |
| API física reportada | 1.4.341 |
| Loader / API solicitada por el probe | 1.4.363 / 1.3.0 |
| `maxColorAttachments` | 8 |
| Features consultadas | 16, todas reportadas como soportadas en esta GPU |
| Formatos consultados | 10 |
| Familias de colas | 5 |
| Suma de heaps device-local | 11.787.042.816 bytes (capacidad, no memoria libre) |
| Capa de validación Khronos | 0 errores |

Se han comparado campos de identidad, features, límites, extensiones, formatos, colas y memoria con la herramienta `vulkaninfoSDK.exe` del SDK instalado, no con los propios resultados del probe. El informe `verification.json` registra **97 checks independientes PASS**; el verificador también rechaza una feature alterada deliberadamente.

El loader emite advertencias por capas implícitas de overlays ya instaladas (Epic/Overwolf); se guardan en stderr. No hubo errores de validación ni se modificaron esas capas o su configuración.

## Alcance de E3

**E3 de OunceVK/Switch 2 sigue pendiente.** Esta entrega prepara una herramienta y una referencia de escritorio. No demuestra soporte en la consola, presentación de frames, shaders GCN→SPIR-V, rendimiento ni disponibilidad de RAM bajo kaiHEN.

Para avanzar E3 hará falta compilar e integrar el probe con el loader/arranque real de OunceVK en hardware y guardar un segundo informe. Después se podrán comparar las capacidades con la referencia Windows y probar usos concretos del renderer. No se recomienda marcar un gate como superado únicamente por esta consulta.

## Reproducir

Desde `me1-sw2`:

```powershell
./scripts/build-vulkan-probe.ps1 -VulkanSdk C:/VulkanSDK/1.4.363.0
./out/codex-vulkan/build/me1_vulkan_probe.exe --validation
```

Guardar stdout como JSON y stderr aparte. El verificador y las rutas de referencia están documentados en `renderer/probe/README.md`. El programa finaliza tras las consultas; no deja un proceso de sondeo en segundo plano.
