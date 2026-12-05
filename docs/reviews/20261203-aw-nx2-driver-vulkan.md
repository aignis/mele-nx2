# Lo aprovechable de aw-nx2: prueba de driver Vulkan (03-12-2026)

Orquestador: el usuario quiere revisar esto antes de lanzarlo. **No es una orden de implementar todavía.** El auditor externo ha revisado [aw-nx2](https://github.com/HDErick/aw-nx2/blob/switch2/README-switch2.md) y su `docs/switch2.md`. Es un port de Call of Duty: Advanced Warfare (Xbox 360) a la Switch 2, en NRO bajo kaiHEN. No ha modificado ningún árbol del equipo.

## Conclusión

- **No aporta técnicas de CPU.** aw-nx2 traduce PowerPC a C++ con XenonRecomp y lo compila con clang. Nuestro lift emite ARM64 directamente desde x86-64, así que su parte de CPU no se traslada.
- **Sus 59,5 fps no se pueden comparar con ME1.** Es un juego de Xbox 360, mucho más ligero que ME1 en PS4.
- **Lo único con posible efecto en fps es el driver Vulkan.** Dibujan con el NVK del "Switch 2 Horizon Mesa 26.2.7 SDK" (`mesa-26.2.7-switch2-horizon-sdk.zip`, el mismo que usan OpenBLOPS-NX y bo2-switch-port), no con OunceVK. Nosotros usamos OunceVK (`runtime/switch/Makefile.replay`, `Makefile.runtime-lift-gfx`).

## Por qué interesa la prueba

- En `20261201-hipotesis-memoria-rendimiento-133.md`, la hipótesis 1 dice que OunceVK hace `dc civac` + `dsb sy` tanto en `vkFlushMappedMemoryRanges` como en `vkInvalidateMappedMemoryRanges`, con unos 50 MB/frame desde `T351`.
- No se sabe si el NVK del SDK de Mesa 26.2.7 hace lo mismo: el auditor no ha visto su código. Puede ser mejor, igual o peor. Solo se sabe midiéndolo.
- Detalle de enlazado que documenta aw-nx2: el `libvulkan.a` de `portlibs/switch2/lib` de ounce-devkit **es OunceVK**. El `libvulkan.a` del SDK de Mesa es un script de enlazado (`INPUT(-lmesa_vulkan ...)`) que pierde contra el anterior en el orden de búsqueda. Por eso enlazan `lib/libmesa_vulkan.a` (80 MB: NVK, NAK, NIL, NIR y el winsys) **por ruta completa**, además de `libz`, `libzstd` y `libexpat` de los portlibs de Switch. El `.map` del enlace muestra cuál ha entrado.

## Reglas

- **Una candidata aislada sobre la base 133.** Se mide con el protocolo congelado `8588962f`: puerta funcional 30→150, umbral G = máx(15 %, 3 × ruido A/A) y validación final en la Switch.
- **No sustituye ni frena** la tarea de `dc cvac` en OunceVK de la hipótesis 1. Si las dos salen, se comparan entre sí.
- **Sin cambios de reloj.** aw-nx2 también usa los relojes del sistema.
- **Licencia.** aw-nx2 hereda la licencia de aw-nx: se toman ideas, no código, salvo que `docs/reuse-policy.md` lo permita.

## Tareas

1. **D0. Conseguir el SDK y comprobar capacidades (barato, bloqueante).**
   - Obtener `mesa-26.2.7-switch2-horizon-sdk.zip`. Anotar de dónde sale y su hash.
   - Enlazar el probe de capacidades Vulkan (`docs/14-vulkan-capability-probe.md`, `probe/nro`) con `libmesa_vulkan.a` por ruta completa y ejecutarlo en la Switch.
   - Hecho: informe con las extensiones y funciones que usa el `video_core` de shadPS4 (int8/16/64, subgrupos, descriptor indexing, `VK_NN_vi_surface` o la superficie equivalente), comparado línea a línea con OunceVK. Si falta algo imprescindible, se para aquí.
2. **D1. Leer cómo sincroniza memoria el NVK de Mesa 26.2.7 (barato, en paralelo con D0).**
   - Desensamblar la ruta de `vkFlushMappedMemoryRanges` y `vkInvalidateMappedMemoryRanges` en `libmesa_vulkan.a`, o encontrar su fuente si el SDK la publica.
   - Hecho: decir qué hace en cada sentido (`dc cvac`, `dc civac`, nada porque la memoria es coherente, u otra cosa) y con qué tipos de memoria.
3. **D2. Replay A/B (medio, solo si D0 pasa).**
   - Compilar `replay.nro` dos veces sobre la misma captura: una con OunceVK y otra con NVK de Mesa 26.2.7, sin otros cambios.
   - Hecho: tiempo de CPU por frame en submit y flush/invalidate, tiempo de GPU por frame e imagen idéntica, según el protocolo. Incluir el `.map` de cada enlace como prueba de qué driver entró.
4. **D3. Runtime completo A/B (caro, solo si D2 supera G).**
   - El mismo cambio en `runtime-lift-gfx` sobre la base 133, con la puerta funcional 30→150 y la validación en la Switch.

## Notas menores, sin efecto en fps

Para quien lleve la caché de shaders (`20261130-shaders-modelo-melee.md`):

- **Caché de shaders en disco del driver.** aw-nx2 la desactiva (`MESA_SHADER_CACHE_DISABLE`) porque se leía entera antes del primer frame (466 MB en `sdmc:/config/mesa/shader-cache` tras unas sesiones), y su caché de pipelines ya guardaba lo mismo. Conviene comprobar si OunceVK mantiene una caché parecida en la SD y cuánto tarda en leerla al arrancar.
- **Guardado de la caché de pipelines.** La guardan cada 10 segundos durante la partida, no al salir. Su caché llegaba a 290 MB y guardarla al cerrar tardaba más de lo que permite Close Software del menú HOME.
- **Cierre desde HOME.** Cuando el sistema pide cerrar, terminan el proceso al momento con `ISelfController` Exit (como bo2-switch-port). Así el sistema no lo mata con un crash. Es robustez, no rendimiento.

## Descartado

- **Resolución fija a 720p con escalado al presentar.** Solo ayudaría si ME1 estuviera limitado por la GPU, y ahora lo está por la CPU. Además, ME1 dibuja a 1080p (`VO_WIDTH 1920` en `lift_videoout.c`), así que bajar a 720p exigiría tocar la resolución del propio juego. Se reconsidera si D2 o D3 muestran que la GPU limita.
- **Usar todos los núcleos.** Ya está en marcha con el trabajo de máscaras de núcleo y multinúcleo del GC.
- **Plegado de memoria en cada acceso y guest de 4 GB en un bloque del heap.** Arregla la doble ventana de memoria de la Xbox 360, que no tenemos. Cuesta 4 instrucciones por acceso y aw-nx2 no lo ha medido.
- **Relojes.** Se usan los del sistema, sin overclock.
