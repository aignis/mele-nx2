# UniqueBuffer: parada terminal VMA/BDA sobre a51363f2

Rama aislada e1/unique-buffer-fatal-close, base
[a51363f2](https://github.com/aignis/mele-nx2/commit/a51363f2dc448332c2fc634b8ffa757907d45b7c).
Se conserva G3. No se añade recuperación/reintento G4 ni política de GC preventivo.

## Contrato del overlay para E3/E2

scripts/t8_unique_buffer_fatal_overlay.py expone apply(upstream, root, save, switch),
consumido tras G3/G4 por t8_prepare_overlay.py. Solo modifica las rutas terminales
UniqueBuffer::Create, la inicialización nula de allocation en su constructor y el
registro de diagnóstico al crear el allocator. Es independiente del overlay GC
preventivo de E3 y no cambia layouts ni el ownership del GC.

- VMA: el VkResult real permanece en scope; t8_oom_report de 053c7d1f persiste el
  volcado rico. Después se escribe y sincroniza el journal terminal y se aborta.
- BDA cero: se destruye exactamente una vez el VkBuffer/VmaAllocation local recién
  creado, se registra cause=bda_zero sin inventar un VkResult y se aborta.
- Los miembros buffer/allocation/bda_addr solo se publican después de éxito total.
  allocation se inicializa explícitamente a null; en G3 no tenía inicializador.
- No retorno a Buffer/TryMakeBuffer/CreateBuffer en ninguno de los fallos; por ello
  no se alcanza la construcción/publicación del nuevo SlotId por esa llamada.

Los dos ficheros t8_oom_diag.cpp/.h se importan byte a byte de
[053c7d1f](https://github.com/aignis/mele-nx2/commit/053c7d1fe8da608de5ca8169c782d60561630d96).
Se incluyen exactamente una vez en buffer.cpp mediante t8_buffer_fatal_diag.cpp.
La inicialización añade un descriptor preabierto independiente para
sdmc:/me1/t8-buffer-fatal.log, con build/run/tick y causa. El journal terminal usa
buffer de pila y no necesita el lock ni scratch compartido del escritor OOM.
No LOG_*, handlers de excepción, heap ni reintentos de asignación en el hook.

El write maneja escrituras cortas/EINTR; fsync se completa antes de abortar en las
pruebas. Ante error permanente de I/O o descriptor no disponible la ruta sigue
siendo terminal: no puede garantizar almacenamiento persistente en un destino que
falla. E2 debe verificar apertura y persistencia sobre la SD real, además de los IDs
reales de sesión. No se convierte un error de disco en retorno de un Buffer vacío.

## Inyección por proceso y límites de la prueba

Banco /home/icasula/e1-buffer-fatal-final-20261124.
La prueba extrae sin reimplementar el struct, helpers, constructor, reset y Create
reales del overlay generado; usa Vulkan-Hpp/VMA headers reales y funciones VMA/BDA
inyectadas. No es una prueba del allocator real ni del renderer completo. Usa IDs de
sesión sintéticos explícitos para probar correlación y fichero real con fsync.

| Proceso corregido | Asignaciones | Consultas BDA | Destroy | Retorno/publicación/uso | fsync completados | Parada |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| VMA OUT_OF_HOST_MEMORY | 1 | 0 | 0 | 0/0/0 | 2 | SIGABRT |
| BDA cero | 1 | 1 | 1 | 0/0/0 | 1 | SIGABRT |

Cada proceso termina con ownership sin publicar y live=0. El padre lee los dos
journals después de SIGABRT. Para VMA comprueba VkResult=-1 (no un -2 fijo) y el
result_u32 correspondiente en el diagnóstico 053; para BDA exige causa propia y
vk_result_available=0. Se inyectan además write corto de 7 B y EINTR en write/fsync.
La sonda de publicación/uso es código venenoso inmediatamente posterior a Create,
no una instrumentación global de todos los SlotId del renderer. La ausencia de
retorno y publicación de ownership impide alcanzarlo. Los controles negativos con
el cuerpo literal de G3 en a51363f2 retornan y alcanzan esas sondas en ambos fallos.
No son evidencia de un contador global de IDs del banco GPU.

Los TUs completos buffer.cpp y vk_instance.cpp también se compilan en host y con
devkitA64 O2. Archivo Switch de dos miembros: ISA PASS, 0 MRS TPIDR_EL0, 0 prohibidas.
Los comandos y hashes se conservan aquí. No hay NRO ni integración ni despliegue.
El banco con enlace completo, su mapa/ELF y el inventario #426/#574 son la siguiente
entrega separada. E2 deberá repetir la comprobación de composición/ABI, símbolos
únicos, session IDs, ISA y persistencia en el binario Switch final.

```
python3 tests/buffer_fatal/run.py /home/icasula/buffer-fatal-NEW
```

El runner requiere una carpeta nueva en ext4; genera el overlay actual, compila
las variantes corregida y negativa y deja cada ejecución y su mmap de contadores
separados. PROGRESS.md registra esta entrega. Los objetos/bancos grandes quedan
fuera del repositorio. El GC de E3 no se ha modificado.
