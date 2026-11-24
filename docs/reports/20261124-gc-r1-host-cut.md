# GC R1 host cut

Estado: R1 corregido en el generador; prueba GPU-dirty bloqueada antes de inicializar video_core.

## Cambio y límites

`DownloadBufferMemory` ya no difiere un cierre que referencia su marco local ni el
`Buffer` expulsado. El cierre posee `copies`, offsets, direcciones y tamaños por valor,
conserva solo el puntero estable de `MemoryTracker`, y se mueve a `DeferOperation`.
La ruta de emergencia OOM y su conversión VMA a excepción fueron retiradas: R2/R3
siguen abiertos según `8fe8553` y `51560e2e`.

El modo `T8_BUFFER_GC_HOST_TEST` selecciona el mismo cuerpo GC en PC, fuerza únicamente
presupuesto/edad mediante `T8_FORCE_BUFFER_GC` y registra callbacks no vacíos. No cambia
la producción sin esa macro.

## Coherencia ABI y resultado

La receta `scripts/t8_gc_r1_host_test.py` genera desde f952, excluye el stub Switch
`sdl_window.h`, recompila backend/main/readback y los 38 TU de video_core/Core::Memory
del mismo `compile_commands.json`, incluido `buffer.cpp`, con los mismos headers,
libc++, ASan y `ME1_PC_PIPELINE_CACHE_OVERLAY`. No reutiliza objetos video_core.

Salida final: `/home/icasula/e3-gc-r1-20261124-1205`. Los 41 pasos de compilación
terminaron correctamente y enlazó `native-replay` SHA-256
`094f0f3c0751e2a9f696d1010fe7e3f2fc53cd813b845aa482161b153f5bc020`.
`buffer.cpp.o` es `11d429b8...8bf94`; `buffer_cache.cpp.o` es
`1722f29e...afa58`.

La ejecución con timeout termina por SIGTRAP (133) al final de la inicialización de
`WindowSDL`, antes del primer marcador `T8B_INIT`, antes de `lift_vc_init`, antes de GC
y sin informe ASan. Por tanto no se obtuvo todavía un readback GPU-dirty y no se
atribuye el trap a R1. Log: `run.log`; log X: `run/xvfb.log`.

Control de entorno: el ejecutable conservado
`/home/icasula/e3-t8b-nodrain-native-20261123/native-replay`, misma captura y receta
Xvfb, completa seis drains, tres presentaciones y shutdown en
`/home/icasula/e3-gc-control-run/run.log`. Esto acota el bloqueo al ejecutable
reconstruido/harness, no a captura, driver ni Xvfb. Falta aislar qué TU/configuración
reconstruida introduce el trap y solo entonces repetir el callback real bajo ASan.
