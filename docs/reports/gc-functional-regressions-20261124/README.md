# Dos regresiones funcionales del GC preventivo

Base exacta: [40e14f6d](https://github.com/aignis/mele-nx2/commit/40e14f6dfeb5b61227a61fa3d56cd77cd5ce9a8f).
Rama aislada `e1/gc-functional-regressions`. Solo se añaden ficheros de prueba,
receta y evidencias, además de PROGRESS.md. Los overlays productivos permanecen
byteidénticos a la base. No se modifica integration/me1, ME1, el corpus o ningún NRO.
No se ejecuta el juego ni se afirma una prueba hardware Switch.

## Resultados ejecutados

| Prueba | Variante | Resultado | Observación real |
|---|---|---|---|
| TextureCache | filtro productivo | EXIT=0, PASS | buffer solapado conservado; control limpio expulsado |
| TextureCache | solo filtro image_overlap retirado | EXIT=1 esperado | buffer solapado expulsado; aserción de conservación falla |
| prepare_depth | guarda y OnSubmit productivos | EXIT=0, PASS | profundidades 1,2,1 conservan el buffer; profundidad 0 lo expulsa |
| prepare_depth | solo predicado sustituido por true | EXIT=1 esperado | buffer expulsado ya en profundidad 1; aserción falla |

Todos los casos se ejecutaron con Vulkan real (lavapipe), VMA real, Liverpool,
Scheduler, Rasterizer y validación Vulkan bajo Xvfb. Cero VUID nuevos; solo aparece
el preexistente `VUID-VkDeviceCreateInfo-pNext-pNext`. Los negativos conservan los
mismos tests, objetos restantes y flags; sus deltas fuente están en
[negative-source-deltas.patch](negative-source-deltas.patch). No son mocks del GC.

## Imagen modificada mediante ruta productiva

`tests/t8_gc_functional_regressions.cpp`, modo `texture`:

1. Crea dos buffers limpios de 65536 B mediante ObtainBuffer sobre arena guest
   identity-mapped. Ninguno está picked ni expuesto por DMA.
2. Crea una imagen RGBA8 128x128 solapada con el primer buffer mediante
   TextureCache::FindImage y FindRenderTarget. Solo el binding no cuenta aún como
   contenido GPU escrito: HasGpuModifiedImageInRegion devuelve false.
3. Ejecuta Image::Clear y Scheduler::Finish: comando Vulkan de clear productivo,
   sin escribir flags desde el test. La consulta real pasa a true. El segundo
   buffer no se solapa con imagen; el primero sigue CPU/GPU limpio por sus trackers.
4. Fuerza el GC productivo con T8_FORCE_BUFFER_GC=1. Se conserva el solapado y se
   expulsa el control limpio: 65536 B omitidos y 65536 B expulsados.
5. El negativo retira exclusivamente `|| image_overlap` de la condición de
   clean_up en el CPP generado; ambos buffers se expulsan y falla la aserción
   prevista. Demuestra que la conservación depende del filtro de TextureCache.

La prueba confirma la conservación del buffer y la clasificación de imagen tras
un clear real; no añade comparación de píxeles ni readback de esa imagen.

## Localización de bancos y acceso a la guarda real

Se localizaron ANTES de añadir la entrada:

- `scripts/test-gnm-render-qemu.sh`: compila test_videoout, test_gnm_submit_flip y
  test_render_job para qemu-aarch64-static; no enlaza vk_rasterizer.cpp, TextureCache
  ni Vulkan. No puede alcanzar esta guarda.
- `scripts/t8_cross_preflight.py`: comprobaciones devkitA64 fsyntax-only; no ejecuta.
- `scripts/t8b_build_library.py`: SDK/libounce + libvulkan/libnx y banco de enlace
  completo, cuyo resumen declara executed=false. Ese banco no es un ensayo de
  Draw/Dispatch/OnSubmit. La receta fuerza include de t8_guest_memory.h para Switch.
- Banco host existente t8_gc_preventive_test y banco ABI cerrado de E1: sí ejecutan
  VMA/Vulkan, pero el wrapper de vk_rasterizer.cpp es solo defined(__SWITCH__);
  por tanto el host normal elige la rama original SIN prepare_depth. Añadir un test
  que llamara únicamente a ese OnSubmit host no cubriría la guarda.

El probe compiló la rama real en host. Su única dependencia de compilación ausente
fue `T8::GuestCast<float*>` en BindResources; su declaración en t8_guest_memory.h
está bajo __SWITCH__. Se conserva el fallo exacto en probe-rasterizer.log y la
compilación corregida EXIT=0 en probe-rasterizer-with-shim.log.

Cambio mínimo IMPLEMENTADO SOLO EN LA COPIA GENERADA DE PRUEBA:

- ampliar el wrapper de ese único CPP con `defined(T8_GC_PREPARE_TEST)`;
- forzar include de `tests/t8_gc_host_guestcast.h`, identidad equivalente al cast
  del host sobre la arena mapeada, para esa llamada ajena a la guarda;
- añadir `tests/t8_gc_prepare_entry.inc` dentro de la rama activa de ese mismo TU.
  La entrada construye los ScopedPrepareGuard REALES del namespace anónimo y llama
  al Rasterizer::OnSubmit REAL; no copia clases ni sustituye caches.

No cambian el cuerpo RAII, el predicado ni las llamadas GC del positivo. Sus hashes
fuente constan en prepare-source-provenance.json. La entrada observa después de
OnSubmit en profundidades 1,2,1,0 y verifica el registro del buffer en cada paso.
El negativo cambia solo `if (prepare_depth == 0)` por `if (true)` y falla en la
primera observación. La prueba cubre la guarda y su puerta real; no ejecuta un
pipeline Draw/Dispatch completo ni una llamada Draw anidada en consola. Los cuatro
sitios de ScopedPrepareGuard productivos permanecen intactos.

## Procedencia y cierre del banco

Se reutiliza READ-ONLY el banco ABI cerrado del
[traspaso 42b03627](https://github.com/aignis/mele-nx2/commit/42b036274a74d38375962fe09a5571669d3f17b1),
`/home/icasula/e1-gc-link-closed-final-20261124`. ELF base SHA256
`f95e90ffbe07147a04d38e1ec4fc01a4ffddba85759325837a031614c2f3a013`.
Antes del enlace se comprobaron contra su inventario 395 objetos directos y 121
archivos: todos conservan los hashes. Su banco ya cerraba los layouts Shader::Info
y Sirit; no se vuelve al archivo antiguo ambiguo de E3.

El overlay se genera de nuevo desde 40e14f6d. Frente al banco base cambian dos
headers (buffer.h y t8_cache_identity.h) y cuatro CPP. Se reconstruyen todos los
consumidores conocidos de esos headers y todos los CPP cambiados: 25 TUs, además
de backend, readback y este test, 28 objetos en total. El resto del banco y sus
archivos se conservan byteidénticos. Ningún consumidor afectado queda en un archivo
sin reconstrucción. delta-closure.json registra selección y archivos idénticos;
baseline-pin-summary.json fija inventario completo y su SHA. Los hashes de objetos,
comandos exactos y flags están en compile-results.json. El enlace genera su propio
mapa y dependencia; no se sobreescriben mapas del banco base.

Esta es validación funcional HOST de los dos componentes; el cierre ABI del NRO
final y la revisión de composición siguen correspondiendo a E2/E3/Investigador.
No se amplía por ello la cobertura R1 ni se afirma calibración de consola.

## Comandos y artefactos

Desde `/home/icasula/e1-console-crash` en la rama de esta entrega:

```sh
python3 -m py_compile scripts/t8_gc_functional_regressions.py
python3 scripts/t8_gc_functional_regressions.py <directorio-ext4-nuevo>
# Reanudar únicamente con fuentes/headers/comandos de firma idéntica:
python3 scripts/t8_gc_functional_regressions.py /home/icasula/e1-gc-functional-final-20261124 --resume
```

La ejecución final completó mediante --resume 25 objetos ya compilados con firma
verificada y los tres custom restantes. Se corrigió previamente la lectura de un
-c duplicado heredado del comando custom; no se cambiaron flags ni código de los
25 objetos conservados. Todos los objetos de la selección se compilaron durante
esta tarea. Los dos negativos se compilaron y enlazaron aparte; las cuatro
ejecuciones finalizaron con los códigos previstos en results.json y commands.json.

Banco: `/home/icasula/e1-gc-functional-final-20261124`.
Ejecutable positivo: `native/positive`, 102181928 B, SHA256
`232bddac1fca23b8a3329b4955a792e50e6c5998a97a726f67746b612f0564ff`.
Negativos: `native/no-image-filter`, `native/no-prepare-gate`.
Los tres ELF, mapas y logs de compilación completos quedan en ext4. Logs de las
cuatro ejecuciones, resultados, comandos, deltas y hashes pequeños se versionan
aquí. Sin jobs propios pendientes. Pendiente revisión conjunta de E3.
