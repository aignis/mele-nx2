# Emulador genérico de PS4 como NRO en Horizon: punto de partida y pasos (29-11-2026)

Orquestador: el usuario ha pedido al auditor externo que investigue cómo conseguir un emulador genérico de PS4 que corra como NRO en la Switch 2. Esto es una línea nueva, separada del port de Mass Effect. No debe frenar el trabajo actual: propongo empezar solo por los pasos 1 a 3, que son baratos y deciden si merece la pena seguir. No he modificado ningún árbol del equipo.

Las conclusiones sobre FEX y sus forks salen de README, PR y documentación, no de leer su código.

## Conclusión

Es técnicamente viable: Horizon con kaiHEN ya permite JIT y otros proyectos lo usan. El mejor punto de partida es **shadPS4 upstream (HLE y cargador) con FEXCore como CPU y nuestra `libshadps4_videocore_sw2.a` como GPU**. El fork de Android no sirve como base, solo como referencia. El riesgo principal es el rendimiento en la CPU de la Switch 2.

## Qué está demostrado en la Switch 2

- **Hay JIT con kaiHEN.**
  - [Eden-NX2](https://github.com/davidkalil10/eden-nx2), un emulador de Switch 1 que corre como NRO en la Switch 2, usa Dynarmic con memoria JIT de doble mapeo RW/RX y un pool de 208 MiB.
  - [SW2PS2](https://github.com/Rodpad/SW2PS2), un emulador de PS2, también compila código en ejecución.
  - Nuestro SDK declara la misma API (`jitCreate`, `kaihenMapJitAlias`, `kaihenPublishJitAlias`; ver `docs/switch2-port.md`). `dist/jit.nro` se compiló el 18-nov pero **nunca se ejecutó en la consola**: no existe ningún `jit.log`.
- **No hay protección de memoria por hardware ni `SIGSEGV` utilizable.**
  - SW2PS2 lo dice expresamente.
  - Eden evita `mmap` y `SIGSEGV` con tablas de páginas por software.
  - shadPS4 y FEX dependen de ambas cosas, así que es la limitación más importante.
- **No se puede colocar la memoria en las direcciones que espera el juego.**
  - El eboot de un juego de PS4 se carga en `0x400000` ([shadPS4 PR #2879](https://github.com/shadps4-emu/shadPS4/pull/2879)).
  - Horizon no deja elegir esas direcciones. Nuestro runtime ya lo resuelve con base más offset en `x28`.
- **Detalles de plataforma publicados por SW2PS2 y Eden:**
  - `WFE` nunca despierta en la Switch 2.
  - La consulta estándar de núcleos devuelve cero.
  - Eden fija la afinidad a 6 núcleos (máscara `0x3f`), no a 8 como dice `docs/03-goal-60fps.md`.

## De dónde sacar cada pieza

### 1. CPU x86-64 → ARM64: FEXCore

- Es el traductor más maduro, con licencia MIT, y el que usa el fork de Android.
- Su núcleo ya funciona sin la capa de Linux. En los módulos WOW64 y ARM64EC de Windows, las llamadas al sistema las resuelve otro componente ([wiki de FEX](https://wiki.fex-emu.com/index.php/Development:ARM64EC)). Aquí ese componente sería el HLE de shadPS4.
- Hay forks que ya resolvieron dos de nuestros problemas, aunque ninguno está en upstream:
  - [El de macOS](https://github.com/ke7in-zz/FEX) coloca la memoria del juego en una ventana con offset y respeta W^X.
  - [El de iOS](https://github.com/willfaust/FEX/pull/1) usa un pool JIT de doble mapeo.
- A favor: hasta donde sabe el auditor, los juegos de PS4 no pueden generar código en ejecución. Debe confirmarse. Si es así, apenas hay código automodificable que detectar, y basta con invalidar la caché al cargar o descargar módulos.

### 2. HLE y núcleo del sistema: shadPS4 upstream

- Aporta el cargador de eboot y prx, el kernel, los hilos, los ficheros y las bibliotecas de sistema. Es lo que hace genérico el emulador.
- La unión entre HLE y FEX ya está resuelta en [shadps4-arm64-021](https://github.com/zgj3880888/shadps4-arm64-021):
  - Los símbolos HLE se registran con veneers x86.
  - Las llamadas de vuelta al juego entran por FEX.
  - Las señales del juego se entregan a través de FEX en la frontera del HLE (`Core::Fex::DeliverGuestOrbisSignal`).
- Ese núcleo se usa como referencia, no como base. Es un ELF de Linux con glibc, que corre en un userland Debian dentro de Android, y gran parte de su código es pegamento para Android (SAF, IPC, servidor X).

### 3. GPU: `libshadps4_videocore_sw2.a`

- Ya corre en NVK/OunceVK. Es la parte que no tiene ningún otro proyecto.
- Falta una pieza genérica: sin protección de páginas, la caché de buffers no detecta las escrituras de la CPU en memoria de GPU.
  - Con JIT, la solución natural es que el traductor marque como sucias las páginas que modifica cada escritura. SW2PS2 hace lo mismo para la memoria de código.
  - El análisis de escritores de la arena que se hizo para Mass Effect no se generaliza a otros juegos.

### 4. Plataforma: libounce, OunceVK y kaiHEN

- Eden-NX2 y SW2PS2 son la referencia para la capa de Horizon: hilos, relojes, JIT y salida limpia a hbmenu.
- Según SW2PS2, las versiones de OunceVK del 20261118 al 20261123.1 crashean al volver a hbmenu.
- Eden-NX2 se compila con SDL3 para Switch 2. shadPS4 usa SDL3 para entrada y audio, así que eso ahorra trabajo.

## Pasos

1. **Ejecutar en consola el `dist/jit.nro` existente.** Hecho: `sdmc:/jit.log` con `ARENA_OK` y `THREAD_OK`, o el `Result` del fallo. Agrupar con la próxima petición de consola.
2. **FEXCore solo, en Horizon.**
   - Compilarlo con devkitA64 usando el doble mapeo de kaiHEN, la memoria del juego como ventana con offset y sin señales.
   - Usar como referencia los forks de macOS e iOS.
   - Hecho: un subconjunto de los tests de ensamblador x86 de FEX pasa en consola.
3. **Medir y decidir si se sigue.**
   - Ejecutar en consola bucles x86-64 representativos (enteros, memoria, llamadas indirectas, atómicos) y compararlos con el ARM64 nativo equivalente.
   - Hecho: sobrecoste medido y una decisión explícita de seguir o parar.
   - Con unos 6 núcleos A78C cerca de 1 GHz frente a 7 Jaguar a 1,6 GHz, un sobrecoste alto deja solo juegos ligeros.
4. **El núcleo de shadPS4 en Horizon.**
   - Gestor de memoria sobre la ventana con offset, hilos del kernel con hilos de libnx, sistema de ficheros sobre `sdmc:`, y unión con FEX como en el fork ARM64.
   - Hecho: arranca un homebrew sencillo de PS4, por ejemplo uno de OpenOrbis.
5. **Conectar `video_core`, entrada y audio.** Incluye el seguimiento de escrituras por software. Hecho: ese homebrew dibuja en pantalla.
6. **Mass Effect como primer juego comercial.** Ya existen el dump, el comportamiento esperado y la versión AOT. Hecho: la primera comparación entre FEX y la traducción estática en la misma consola.
7. **Generalizar:** compatibilidad con más juegos, uso de núcleos y caché de traducción.

## Riesgos

- **Rendimiento.** Un traductor dinámico añade sobrecoste en una CPU que ya va justa. El paso 3 es el que decide.
- **Portar FEX.** La ventana con offset, el doble mapeo y la ausencia de señales son tres cambios profundos. Solo hay precedentes en forks.
- **kaiHEN es experimental.** Solo documenta soporte para firmware 23.0.1 o anterior.
- **Licencias.**
  - shadPS4 es GPL-2.0 o posterior y FEX es MIT, así que el conjunto puede publicarse como GPL.
  - Eden y SW2PS2 son GPL-3.0: copiar código de ellos obliga a GPL-3.0.
- **Capacidad.** Compite con el port de Mass Effect. Hay que tratarlo como una línea aparte.

## Hallazgos útiles ya para el port de Mass Effect

- **Relojes de CPU.**
  - SW2PS2 tiene un ajuste de reloj de CPU de la Switch 2 en su menú, y dice seguir el método de OunceSX2 para fijar los relojes.
  - T977 concluyó que no estaba demostrado que se pudiera subir el reloj.
  - Propuesta: que el Investigador revise cómo lo hace [OunceSX2](https://github.com/nyathea/OunceSX2) (solo lectura) antes de diseñar la sonda.
- **`WFE`.** Comprobar si nuestro runtime usa `WFE` en alguna espera activa: en la Switch 2 no despertaría nunca.
- **Núcleos.** Confirmar cuántos núcleos tiene de verdad la aplicación (¿6 u 8?) y revisar la afinidad de los hilos.

## Órdenes propuestas

1. **E4, en la próxima petición de consola agrupada:** ejecutar `dist/jit.nro` y recoger `sdmc:/jit.log`.
2. **Investigador, solo lectura:**
   - Revisar el método de relojes de OunceSX2 y SW2PS2 y contrastarlo con T977.
   - Comprobar si el runtime usa `WFE`.
   - Confirmar el número de núcleos disponibles para la aplicación.
3. **Después de cerrar el trabajo actual, y solo si el usuario lo confirma:** abrir la línea del emulador genérico con los pasos 2 y 3. El paso 3 decide si se continúa.

## Fuentes

- [Eden-NX2](https://github.com/davidkalil10/eden-nx2)
- [SW2PS2](https://github.com/Rodpad/SW2PS2)
- [OunceSX2](https://github.com/nyathea/OunceSX2)
- [kaiHEN](https://github.com/kaiHEN-NintendoSwitch-2/.github)
- [libnx jit.h](https://github.com/switchbrew/libnx/blob/master/nx/include/switch/kernel/jit.h)
- [shadps4-arm64-021](https://github.com/zgj3880888/shadps4-arm64-021)
- [Bachata S4](https://github.com/JICA98/Bachata-S4)
- [FEX ARM64EC](https://wiki.fex-emu.com/index.php/Development:ARM64EC)
- [Integración de FEX con Windows](https://deepwiki.com/FEX-Emu/FEX/2.5-windows-support)
- [FEX en ReactOS](https://hwbusters.com/?p=113635)
- [Fork de FEX para macOS](https://github.com/ke7in-zz/FEX)
- [Fork de FEX para iOS](https://github.com/willfaust/FEX/pull/1)
- [shadPS4 PR #2879](https://github.com/shadps4-emu/shadPS4/pull/2879)
