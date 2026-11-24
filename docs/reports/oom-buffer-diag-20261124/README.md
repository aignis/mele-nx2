# Diagn?stico de fallo de UniqueBuffer

Delta sobre d8226128; genera un overlay aislado de los dos archivos f952, sin modificar buffer.h ni el overlay de E3. `scripts/t8_oom_overlay.py` recibe el upstream fijado y el vk_instance.cpp del overlay aceptado; los dos objetos generados deben sustituir a sus equivalentes en la futura biblioteca, con `renderer/switch_videocore/diagnostics` en el include path. No se ha construido biblioteca compuesta ni NRO.

Durante la creaci?n correcta del allocator se abre `sdmc:/me1/t8-oom.log` con append, se guardan flags reales del allocator, disponibilidad de la extensi?n y puntero opcional a vkGetDeviceBufferMemoryRequirements. Un fallo de apertura deja el diagn?stico inactivo. Tras un fallo de vmaCreateBuffer y antes del assert se registran el resultado, petici?n, flags, requisitos si existe la consulta, propiedades y estad?sticas por heap/tipo y valores VMA budget/usage. La ruta exitosa de creaci?n del buffer no se modifica.

Budget y usage son estimaciones, no una causa: `budget_extension` y `vma_budget_enabled` se registran por separado; con VMA sin extensi?n sus cifras no describen el presupuesto real del sistema. No hay wrapper global de vkAllocateMemory ni clasificaci?n causal. Los datos son una instant?nea global, no prueba de causa de la petici?n.

Buffer de texto, presupuestos y estad?sticas son est?ticos; un guard at?mico descarta fallos concurrentes sin esperar. El formateo no usa LOG ni asignaci?n; escritura por fd preabierto acotada a 512 llamadas, con EINTR y escrituras parciales; si hay error o se agota el l?mite puede quedar un registro incompleto. Las consultas VMA pueden tomar sus propios locks, y no se afirma ausencia de asignaciones internas del driver Vulkan. No hay fsync en esta ruta.

`tests.log` recoge tests host con malloc forzado a fallar, comprobaci?n de que la ruta propia no solicita malloc, requisitos disponibles/ausentes, valores m?ximos y todos los heaps/tipos, reentrada sin espera, escrituras parciales y EINTR permanente acotado; adem?s compila los dos objetos generados en devkitA64 O2 y audita ISA. El banco usa VMA y Vulkan simulados y no sustituye prueba en hardware.
