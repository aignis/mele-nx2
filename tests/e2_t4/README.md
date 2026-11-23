# T4: probe de heaps y contadores de techo

`vulkan_heaps.c` enumera todos los heaps y memory types de cada dispositivo físico y crea un dispositivo sin superficie. Por cada tipo reserva bloques independientes de 64 MiB hasta obtener un VkResult distinto de éxito o alcanzar maxMemoryAllocationCount; libera todas sus reservas antes de pasar al tipo siguiente y también al limpiar un error. Las reservas son independientes entre tipos, incluso si comparten heap. El límite de asignaciones se informa como `limit`, no como fallo. No enlaza ni toca buffers ni imágenes: éxito de reserva no demuestra backing físico disponible, memoria utilizable simultáneamente ni un techo exacto a granularidad inferior a 64 MiB. Cada registro se vacía al archivo para conservar evidencia parcial. No usa consoleInit. En Switch escribe un nombre nuevo `sdmc:/e2-t4-vulkan-heaps-NNNN.txt` mediante O_EXCL; no se ha ejecutado en consola.

En PC el primer argumento es un límite explícito por tipo (por defecto 64 MiB) para evitar agotar la GPU del equipo; `stop=test_cap` no es un fallo Vulkan ni un techo. Resultado local, RTX 2080 Ti: 3 heaps, 6 tipos, una reserva de 64 MiB y VkResult 0 para cada uno, todas liberadas; log `V:/masseffect/me1-sw2/out/e2-t4-vulkan-heaps-pc.log`.

Desde PowerShell, en la raíz del worktree:

```powershell
& 'C:/Program Files/LLVM/bin/clang.exe' -O2 -std=c11 -I C:/VulkanSDK/1.4.363.0/Include tests/e2_t4/vulkan_heaps.c C:/VulkanSDK/1.4.363.0/Lib/vulkan-1.lib -o V:/masseffect/me1-sw2/out/e2-t4-vulkan-heaps.exe
& V:/masseffect/me1-sw2/out/e2-t4-vulkan-heaps.exe 67108864
wsl -- bash /mnt/v/masseffect/me1-sw2/out/wt-e2-t4-ceilings/tests/e2_t4/build_nro.sh /mnt/v/masseffect/me1-sw2/out/e2-t4-vulkan-nro
wsl -- bash /mnt/v/masseffect/me1-sw2/out/wt-e2-t4-ceilings/tests/e2_t4/run_tests.sh /tmp/e2-t4-final-tests
```

NRO local `out/e2-t4-vulkan-nro/e2-t4-vulkan-heaps.nro`, SHA-256 `6020c06fc9c77a4a08a34f52c5574412437608605dd745e50eb0519f8706f21f`; `check_nro.py` PASS y objdump confirma 0 axflag y 0 cntvct_el0. No se ha transferido a SD ni ejecutado en Horizon.

## Sink y memoria

En el build NRO de integración `GFX=1 CEILING_SINK=1` instala un sink sin renderer y selecciona `MEMTRACE=0` por defecto; el override expl?cito `MEMTRACE=1` reactiva la instrumentaci?n y a?ade su coste. Al pulsar + escribe un archivo nuevo `sdmc:/e2-t4-cpu-ceiling-NNNN.txt` aun con DIAG OFF. Las mediciones son intervalos de reloj monotónico entre flips completados observados por el sink; incluyen scheduler/HLE y no son tiempo de CPU aislado. Se informa cuenta total, media de todos los intervalos y mediana/p95 de hasta los últimos 8192. El volcado es una instantánea al salir, sin asegurar que el hilo guest se haya detenido. No acredita avance visual ni FPS con render.

La contabilidad por propietario se adapta de `4d5d56d89acf24240b89e86a8806e34e22a46c8d`; `MEMTRACE=1` envuelve asignaciones y retiene las primeras cuatro y cada 16 intentos de job, más comienzos de fallos. Añade intentos/fallos de `vkAllocateMemory`, llamadas de `vkFreeMemory`, bytes vivos y pico totales y por propietario, y acumulados. El registro lo vuelca `lift_perf_dump` al salir incluso con DIAG OFF. Solo cuenta las llamadas del renderer interceptadas y los handles registrados; `vk_untracked`, `vk_unknown_free` y liberaciones por destrucción señalan límites. No observa asignaciones internas del driver. La reserva/uso de heap guest se distingue del heap y asignaciones Vulkan del host.

Los tests verifican el tope frente a UINT32_MAX y las tres configuraciones MEMTRACE. El test AArch64/QEMU comprueba el sink a través de `lift_render_flip` con reloj simulado, y los hooks de contabilidad con eventos de asignación/liberación simulados. El probe PC ejecuta llamadas Vulkan reales; no prueba instrumentación dentro del renderer en consola. Los archivos Switch de contadores, el entrypoint del NRO y el renderer con `LIFT_JOB_MEMORY` compilaron por separado; no se ha enlazado ni ejecutado un NRO conjunto instrumentado. `tests/e2_t4/build_host.py` compila el banco host limpio usando 466 objetos históricos externos desde el map de integración, sin correr el juego; los artefactos están en `/tmp/e2-t4-host-build` y el log local en `out/e2-t4-host-build.log`.
