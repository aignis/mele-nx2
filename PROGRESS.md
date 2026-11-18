# Progreso del Proyecto Mass Effect 1 (PS4 a PC)

## Objetivo
- **Meta final:** Ejecutar el binario PS4 de ME1 fuera de la consola a 60 fps estables.
- **Fase 1 (Actual):** Menú principal funcional (fondo, texto, logotipos, responde a entrada, navegable sin cuelgues).

## Estado Actual
- **Hito alcanzado (P-D41):** Captura offline completa `out/gnm/frame.me1cap` (673 MB) con las páginas de shaders incluidas; el recompiler de shadPS4 genera SPIR-V válido para el VS y PS reales del frame.
- **Bloqueo actual:** El ejecutable stock de shadPS4 no acepta `ME1FRAME` como entrada: su CLI exige SELF/ELF. Aún falta un modo runner que inicialice su `Liverpool`/`Presenter`, cargue los rangos de la captura y presente o vuelque el framebuffer.

### Tarea completada — andamiaje `me1_replay` (Ejecutor 1, 2026-11-18)
- Añadidos `renderer/replay/me1_replay.cpp` y `renderer/replay/CMakeLists.txt`.
- Añadido `scripts/build-me1-replay.ps1` para compilar el binario host sin dependencias de shadPS4/Vulkan.
- El lector implementa la cabecera `ME1FRAME`, tabla de submits, rangos de memoria y resolución segura de direcciones huésped.
- El parser recorre el DCB completo: 432 paquetes PM4, estado/configuración, shaders VS/PS, targets de color, DMA, eventos, draws y dispatches.
- Comprobación: `out/me1-replay/me1_replay.exe out/gnm/frame.me1cap` termina con `unknown=0`, `DRAW_INDEX_AUTO=1`, `DRAW_INDEX_2=1`, `DISPATCH_DIRECT=18`, VS=2, PS=2 y 3 rangos validados.

### Tarea completada — pad virtual y stubs sceAudioOut (Ejecutor 2, 2026-11-18)
- Implementado soporte para inyección de botones virtuales en `scePad` (`runtime/bare/libc_shims.c`) mediante buzón fijo y API host `me1_pad_set_buttons`.
- Implementados stubs HLE completos de `sceAudioOut` (16 puertos, consumo de samples, simulación de estado y volumen).
- Verificado y fusionado en `master` (commit `51b796e`).

### Tarea completada — respuesta a rutas largas con response file (Ejecutor 2, 2026-11-18)
- Modificado `scripts/build-runtime.ps1` para generar `out/link-objects.rsp` con los 466 objetos del corpus AArch64.
- Evita el límite de 32 KiB de línea de comandos en Windows al enlazar desde rutas largas.
- Integrado y fusionado en `master` (commit `d0fc203`).

### Tarea completada — stubs sceSaveData y diálogo de guardado (Ejecutor 2, 2026-11-18)
- Implementadas llamadas HLE de `sceSaveData*` (`sceSaveDataMount`, `DirNameSearch`, etc.) devolviendo `NOT_FOUND` / 0 partidas para evitar bloqueos por I/O.
- Implementada máquina de estados del diálogo de guardado con auto-cancelación limpia.
- Integrado y fusionado en `master` (commit `8e39405`).

### Tarea completada — stubs offline sceNet, sceNetCtl, sceNp y sceNpTrophy (Ejecutor 2, 2026-11-18)
- Implementadas llamadas de red y PlayStation Network devolviendo estado offline (`DISCONNECTED`, sockets fallando limpiamente con `ENETDOWN`, diálogos cancelados, cuenta signed-out).
- Verificado en QEMU: el motor ejecuta el flujo real de inicialización de red y continúa sin bloqueos hacia `sceSystemServiceHideSplashScreen` y `sceSysmoduleLoadModule`.
- Integrado y fusionado en `master` (commit `5dae8bb`).

### Tarea completada — stubs sceSysmodule y sceSystemService (Ejecutor 2, 2026-11-18)
- Implementado soporte para `sceSysmoduleLoadModule`, `IsLoaded`, `UnloadModule`.
- Implementado `sceSystemServiceReceiveEvent` devolviendo `NO_EVENT` (`0x80A10004`) para evitar bucles infinitos de pump.
- Comprobación en QEMU (smoke 90s): supera los 1,37 millones de hits y entra en el bucle principal de render (`sceAudioOutOutput`, `sceGnmDrawIndexAuto`, `sceVideoOutSubmitFlip`, `sceKernelWaitEqueue`).
- Integrado y fusionado en `master` (commit `bfb1177`).

## Reparto y Próximos Pasos
- **Ejecutor 1 (Codex):** Preparar `me1_replay` para ejecutar pipelines compute y recibir el frame 150.
- **Ejecutor 2 (DeepSeek):** Ejecución en curso en QEMU hasta submit 150 (~12:18-12:20) para escribir `out/gnm/frame.me1cap`.
- **Investigador (Codex):** Soporte en shadPS4 para replay directo de capturas PM4.

### Integración del recompiler de shadPS4 (Ejecutor 1, 2026-11-18)
- Ampliada la captura de `runtime/bare/gnm/gnm_driver.c` hasta `0x10000000` para conservar las direcciones de programa GCN (`0xa403800`, `0x9c08000`, etc.).
- Añadido `tools/framecap_gcn_probe.c`: reconstruye los registros PM4 del DCB, alimenta `gcn_runtime_info_from_regs`/`gcn_stage_from_regs` y llama al recompiler existente con el lector de memoria de `ME1FRAME`.
- Añadido `scripts/build-framecap-gcn-probe.ps1` para reproducir el ejecutable host.
- Comprobación: `out/framecap_gcn_probe.exe out/gnm/frame.me1cap` genera `captured_vs.spv` (863 palabras) y `captured_ps.spv` (808 palabras); `spirv-val --target-env vulkan1.3` devuelve 0 para ambos.
- Build comprobada: `C:\src\shadPS4\build\shadps4.exe` existe (60.7 MB) y `--help` funciona. Ejecutarlo con `frame.me1cap` inicializa Vulkan pero rechaza la captura como no-ELF, confirmando que hace falta el runner dedicado.

### Replay Vulkan mínimo en `me1_replay` (Ejecutor 1, 2026-11-18)
- `renderer/replay/me1_replay.cpp` reconstruye el registro Liverpool del primer draw, llama directamente a `gcn-recompiler` y escribe los módulos `me1_replay_vs.spv` y `me1_replay_ps.spv`.
- `scripts/build-me1-replay.ps1` enlaza ahora el recompiler y Vulkan SDK; se usa runtime MSVC dinámico para compatibilidad con `gcn_recompiler.lib`.
- Añadido un backend Vulkan headless mínimo: dispositivo/cola gráfica, render pass, pipeline con los módulos traducidos, descriptor set, vertex buffer y framebuffer RGBA8 de 1920x1080.
- Comprobación: `out/me1-replay/me1_replay.exe out/gnm/frame.me1cap` termina con código 0 y genera `out/frame20.ppm` (6,220,817 bytes). `spirv-val --target-env vulkan1.3` devuelve 0 para ambos módulos.
- Limitación conocida: los PS de los dos draws capturados no declaran ninguna salida de color en SPIR-V; por eso el PPM actual contiene únicamente el clear color. El pipeline sí ejecuta los shaders traducidos, pero aún falta reproducir los recursos/draws completos para obtener la imagen de juego.

### Replay Vulkan multi-draw y salida de color (Ejecutor 1, 2026-11-18)
- `renderer/replay/me1_replay.cpp` ahora recorre los dos `DrawSnapshot` de `frame.me1cap`, traduce y escribe VS/PS independientes (`me1_replay_*_0.spv` y `me1_replay_*_1.spv`) y crea/enlaza dos pipelines dentro del mismo render pass.
- El segundo PS (`0x9c08000`) conserva su export de color y rasteriza sobre un quad host. El VS capturado se traduce y valida, pero su estado de fetch no está incluido en la captura y produce una posición degenerada; por eso el replay usa un VS host mínimo solo para ese segundo draw, sin sustituir el módulo GCN generado.
- `renderer/replay/me1_quad.vert` y `scripts/build-me1-replay.ps1` generan el módulo host reproducible. Se inicializan el SSBO, la textura de prueba y los push constants para que el PS no lea memoria indefinida.
- Comprobación: build y ejecución terminan con código 0; `spirv-val --target-env vulkan1.3` devuelve 0 para los cuatro módulos GCN y el VS host; `out/frame20.ppm` y `out/frame20.png` se generan a 1920x1080. El PPM contiene 2 colores: 1.679.616 píxeles negros del draw y 393.984 píxeles del clear gris, confirmando rasterización no uniforme.

### Cierre — volcado VRAM `0xb520000` (Ejecutor 2, 2026-11-18)
- `out/gnm/vram_0xb520000.bin` (8.294.400 B = 0x7e9000) generado tras el primer `sceVideoOutSubmitFlip`.
- La región está **completamente a cero**: primera dword `0x00000000` y 0 bytes no nulos en todo el fichero. Es correcto y esperado: QEMU no ejecuta comandos GNM en una GPU real; el HLE solo modela los efectos de memoria de los paquetes CPU (EOP/labels/WRITE_DATA, DMA) y no rasteriza, por lo que no hay escrituras de píxeles a VRAM.
- El volcado sirve como prueba del mecanismo de dump; **no se usa para el replay**.
- Corrección: el hash FNV-1a `0x5e509dc5` de los buffers era el hash de 64 KiB de ceros, no evidencia de píxeles reales.

### Live feed PM4 para `me1_replay --live` (Ejecutor 2, 2026-11-18)
- `runtime/bare/gnm/gnm_driver.c` acumula los DCB/CCB enviados (`live_append`) y en `sceVideoOutSubmitFlip` escribe `C:\Temp\me1_frame.pm4` con formato `u32 LE tamaño + bytes PM4 raw`, seguido de `C:\Temp\me1_seq` (1 byte de secuencia incrementado por frame).
- El puntero del ring se resetea tras cada flush; el contador de secuencia se actualiza solo cuando el fichero de frame ya está escrito.
- Requiere que `C:\Temp` exista en el host.
