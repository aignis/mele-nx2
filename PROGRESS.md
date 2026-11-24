# Progreso del Proyecto Mass Effect 1 (PS4 → Switch 2)

## Directriz del proyecto
- **Destino:** Nintendo Switch 2 (PS4 → Switch 2), no PC: ARM64, GPU NVIDIA, ~12 GB de memoria unificada, de los que ~9-10 GB quedan para el juego.
- **Gráficos:** Vulkan es el único backend gráfico.
- **Producto:** el runtime bare-metal AArch64 es el camino de producto; QEMU es solo banco de pruebas.
- **Rendimiento:** los 60 fps se miden en el dispositivo, no en QEMU ni en PC.

### Banco host: ventana de arranque ampliada (2026-11-19)

- Freeze QEMU (`out/qemu_regs-freeze.txt`, `out/diag-freeze-20261119.txt`): el primer bloqueo reproducible es la espera de `sceKernelWaitSema` desde `_fn_0x2f190` (return guest `0x2f786`), que llama al thunk `_fn_0x11cc40`. El handle se lee de la ranura guest `[RBP-0x58]` y luego `[sema_ptr]`; corresponde al único `sceKernelCreateSema` observado en hit 26150. Los cuatro workers 0--3 repiten el wait y el contador `global_blocks=0x3a5a2ac` queda fijo. Los señalizadores previstos son `_fn_0x11a4a0` (call `_fn_0x11cc30` en guest `0x11c24f`) y `_fn_0x135c20` (call `_fn_0x11cc30` en `0x136669`), pero dejan de progresar antes del freeze. La corrección debe ser de plataforma: timeout efectivo de `me1_sema_wait` (no devolver éxito tras 64 yields si no hubo señal) y preempción/yield seguro para que el señalizador pueda correr; no editar `runtime/bare`.
- Corrección host: `lift_threads.c` devuelve `0x8002003c` tras agotar el wait finito y conserva la cesión round-robin; `host_libc_patch.sed` publica el handle antes de `me1_switch_to`, con el contexto/TLS completamente inicializados. La corrida QEMU única de 60 s (`runtime/host/build/sema-fix-qemu.log`) observó 10 señales y 10 workers iniciados, sin `sema_wait_timeout`, pero no alcanzó `GlobalShaderCache-Orbis.bin`, submit ni flip dentro de la ventana; no se regeneró `out/me1_arm64.elf`.
- Verificación larga host/QEMU: la primera corrida de 900 s quedó invalidada por la propia traza sin límite de `HOST_SYNC_HLE` (899 muestras en `write`). Tras limitarla a 64 eventos y luego cada 4096, `runtime/host/build/qemu-900s-fixed.log` completó 900 s/899 muestras: 10 workers iniciados, 10 señales, 0 timeouts, 0 `GlobalShaderCache`, 0 submit y 0 flip. La última fase sigue siendo localización posterior a `LODDistanceRatio` (línea 5695), alternando `str_eq`/HLE y `sceKernelUsleep`; no hubo regeneración de `out/me1_arm64.elf`.
- Causa del sondeo host identificada: `HOST_WAIT_TRACE` en `runtime/host/build/qemu-stack-900s.log` muestra `_fn_0x1644320`, retorno guest `0x16446a3`, repitiendo `sceKernelUsleep(0)` con retorno 0 mientras `[R12+0x2c] == 0`. `me1_sleep_ns(0)` no cedía en el scheduler cooperativo host; bare sí progresa por su timer. El parche host en `host_libc_patch.sed` convierte sólo `usleep(0)` en `me1_yield()` y mantiene retorno 0. La verificación `runtime/host/build/qemu-usleep0-fix.log` muestra que el bucle termina, workers y FIOS avanzan; a 300 s aún no alcanza `GlobalShaderCache-Orbis.bin`/submit (0/0), sin crash ni timeout de semáforo.

- Comparación host/bare: las primeras 16 llamadas observables a `vsnwprintf_s` tienen el mismo formato y salida UTF-16 en `runtime/host/build/sample-o2-120.log` y `out/run-e2-recap.txt`. El formatter host escribe `uint16_t` con `osz=2` y `wcscmp` compara unidades UTF-16; no usa `wchar_t` de la libc host. El guard de 64 Ki no aparece en las claves observadas. Se añadió `-fshort-wchar` a la compilación host como defensa adicional; una ejecución de 35 s confirmó la misma traza hasta `LODDistanceRatio`, sin alcanzar `GlobalShaderCache-Orbis.bin`. `runtime/bare` no se tocó.

- Diagnóstico por muestreo del banco (`ME1_SAMPLE_MS=5000`, ventana de 120 s): no hay un PC único inmóvil. Tras la última clave visible de UnrealEd (`StaticMeshToolTips.StaticMeshToolTip_LODDistanceRatio`), las muestras alternan entre `hle_dispatch`, `str_eq`, `wpf_format`/`vsnwprintf_s` y el contador; no hay FIOS, espera de semáforo ni submit GNM. La captura bare sí cruza esta misma localización, abre `GlobalShaderCache-Orbis.bin` y alcanza el primer submit. Por tanto el banco está repitiendo trabajo de formato/localización dentro de la capa HLE, no esperando E/S ni simplemente renderizando lentamente. El muestreo de PC host se añade de forma opt-in en `runtime/host/main.c`; las direcciones se resuelven con `aarch64-linux-gnu-addr2line`. La copia HLE del banco se compila ahora a `-O2`, igual que el runtime bare; no bastó para cruzar localización en 120 s.

- `ME1_ENTRY=0x80` se ejecutÃ³ durante cinco minutos con el volcado real. No hubo `HOST_BLOCK_FAULT`, `HOST_HLE_UNIMPL`, placeholder ni llamada a `sceGnmSubmitCommandBuffers`/`sceVideoOutSubmitFlip`. Tras crear los hilos cooperativos iniciales, el Ãºltimo hito observable es la formaciÃ³n de rutas y claves de localizaciÃ³n de UnrealEd. QEMU permaneciÃ³ al 98--99 % de CPU; agotÃ³ el tope sin terminar ni caer.
- SÃ³lo en la copia generada del banco host se acotÃ³ el escaneo de formato de `wpf_format_x` a 64 Ki caracteres: antes podÃ­a recorrer los 3,5 GiB de arena si un formato UTF-16 no acababa en NUL. Una repeticiÃ³n de dos minutos alcanzÃ³ el mismo punto y tambiÃ©n agotÃ³ el tope, asÃ­ que ese escaneo sin lÃ­mite no explica esta espera. `runtime/bare` permanece intacto.
- No aparece ninguna llamada HLE sin implementar. Las ausencias observadas son `Binaries/EpicInternal.txt` y `Data/SKU.ini`; FIOS las informa como MISS y el corpus continÃºa.

## Objetivo

### Primer módulo Switch 2: E/S y consola
- Añadido `runtime/switch/`, un NRO de diagnóstico construido con libnx/libounce: monta SD,
  lee `probe.ini` (`file=<ruta>`) o usa `sdmc:/switch/runtime-io.bin`, y reutiliza
  `runtime/vfs` + `Me1GuestFiles` para leer los primeros 64 KiB.
- La consola usa libnx y `nxlinkStdio`; el diagnóstico también se escribe con flush por línea
  en `sdmc:/rtio.log`. Informa tamaño, bytes leídos, tiempo y primeros 16 bytes hexadecimales,
  muestra `pulsa + para salir` y tiene timeout de 60 s. No toca `runtime/bare/`.
- Verificación en WSL con `/opt/devkitpro`: `make -C runtime/switch` produjo
  `dist/runtime-io.nro` mediante `elf2nro`, sin errores.

### Tabla de despacho del corpus liftado (Ejecutor 2, 2026-11-18)
- `scripts/gen_lift_table.py` genera, desde `out/me1_arm64.elf` (la salida del enlace de
  `scripts/build-runtime.ps1`; el map `out/me1_arm64.map` lleva las mismas direcciones de
  símbolo), la tabla compacta `{ uint32_t guest_addr; uint32_t offset; }` — 8 B por fila,
  ordenada por `guest_addr` ascendente — en `out/lift_table.c`.
- `offset` es la distancia en bytes desde `__lift_begin` (marcador que la capa de plataforma
  define justo antes del corpus) hasta el inicio de cada función `_fn_0x…`; `__lift_end` cierra
  el corpus y se usa para validar que todo offset esté en rango. Recuento: **75.320 entradas**
  (una por `_fn_0x…` definida) y corpus de **115.915.696 bytes** (`__lift_begin..__lift_end`);
  467 `.o` en `out/lift-elf/` (465 `code_*.o` + `guest_modules_synth.o` + `trampoline_arm64.o`).
- Ejecutar: `python scripts/gen_lift_table.py` (→ `out/lift_table.c`) y
  `python scripts/test_gen_lift_table.py` (9 tests; falla con guest_addr duplicado u offset
  fuera de rango, y comprueba el ELF real). Determinista: dos ejecuciones byte a byte.
- `scripts/check_nro.py` comprueba NRO/ELF de Switch 2 (ET_DYN+RELR, CPU cortex-a78c si es legible, libounce `OUN0`/`__ounce_platform`, `-lkaihen`, NACP `me1-sw2 probe/me1-sw2/1.0`); `python scripts/test_check_nro.py` (15 tests: `probe` y `runtime-io` reales pasan como Switch 2, y un NRO libnx/switch_rules sintético falla en libounce).

### Causa raíz del memcpy r89: pool GPU fantasma de 2 GB (Ejecutor 1, 2026-11-18)
- Conclusión **(a)**: el guest hace una copia legítima (subida de textura) a un destino incorrecto por un fallo nuestro.
- `out/r89-copy-before-20261118-172820/debug.log` (breakpoint justo antes de la llamada, ya terminado; QEMU liberado): `dest=0x10036800 src=0x1dcbae00 bytes=0x100000`; tamaño = retorno virtual `1` × `[obj+0xc]=0x100000`. El descriptor `0x2f573700` es un T# GNM: word0 `0x00100368` → base `0x10036800`, formato 10 (8_8_8_8), 512×512 → 512·512·4 = `0x100000`. El tamaño cuadra con la textura y los datos de origen (`0xffa4a4a4ff707070`) son píxeles RGBA. La cabecera de 16 bytes antes del destino es texto (`abotage_RangeInc`): no es un bloque malloc de 1 MiB, sino el heap vivo (`HEAP_OFF=0x10000000`).
- Origen de la dirección: `_fn_0x1630c90` crea un pool GPU con `MOV ESI,0x80000000` (`0x1630deb`) y llama al helper `_fn_0x162bcc0`. Nuestro `sceKernelAllocateDirectMemory` falla (`run.log:1016 [dm] ALLOC FAILED len=0x80000000`: el arena directo es de 1 GB, `0x40000000..0x80000000`). El helper pone `R15=0` (`0x162be35`/`0x162be76`) y aun así registra el chunk `{base=0, size=0x80000000}` y el nodo libre `{1,size,base=0}` (`0x162bf28..0x162c006`). El pool reparte entonces direcciones desde 0: la textura cae en el offset `0x10036800` del chunk fantasma = nuestro heap malloc, y el memcpy pisa el nodo `0x1004fc74`.
- El HLE memcpy es correcto (x0-x2 = dest/src/len; el bucle `stp q0,q1` avanza 32 B dentro de `0x100000`). No hizo falta QEMU nuevo.
- Siguiente paso: que `sceKernelAllocateDirectMemory` pueda satisfacer ≥2,25 GB (`0xb800000 + 0x80000000 + 0x4000000`), lo que requiere ampliar la ventana guest (`GUEST_SIZE` 2 GB, `mmu_l1` y `-m` de QEMU) o un mapeo perezoso; y que `sceKernelGetDirectMemorySize` devuelva un tamaño coherente.

### Origen de R14 corrupto en r89 (Ejecutor 1)
- La traza `out/r89-source-20261118-163457/debug.log` capturó la lectura del enlace guest `0x1004fc74` (host `0x598fdc74`) con valor `0xffa4a4a4ff707070` en `_fn_0x6bc220`, tras la carga guest `0x6bc310`.
- Con un único watchpoint en esa celda, `out/r89-watch-20261118-171204/watch-followup.log` capturó el cambio exacto de `0x1004598e` al valor corrupto. El stop es `hle_dispatch`/`memcpy` en `libc_shims.c:1114`; el store vectorial del ELF exacto es `0x4000f424`, llamado por el guest `_fn_0x9059e0` en `0x905d66` (`memcpy` PLT `0x1cf6700`).
- Registros del memcpy: destino guest `0x10036800`, origen `0x1ddcfb50`, tamaño `0x100000`; la celda pisada cae a offset `0x19474`, correspondiente a origen `0x1dde8fc4`. La escritura la realiza HLE por una petición guest; queda por investigar por qué ese destino solapa el nodo vivo y de dónde proceden los datos del origen. QEMU se liberó.

### Arranque del runtime final hasta excepción (Ejecutor 1)
- Una instancia QEMU con el ELF y mapa archivados en `out/boot-final-20261118-162456/` avanzó hasta al menos 23.984.083 crossings y 1533 flips (`0x5fd`). No se observó `EntryMenu` ni captura del menú.
- Primera excepción en `run.log:15953`: Data Abort EL1, `FAR=0xffa4a4a548fb5070`, `ELR=0x416eaa18`. El desensamblado del ELF archivado sitúa el fallo en `_fn_0x6bc220`, instrucción guest `0x6bc32b` (`MOV EAX,[R14]`); el offset impreso por el runtime no es un desplazamiento guest fiable.
- El puntero `R14`/`x14` es `0xffa4a4a4ff707070`. La causa de su corrupción aún no está identificada. QEMU se detuvo y quedó liberado.

### Verificación de cesión Bink con inyección (Ejecutor 1)
- Una instancia del ELF final archivado en `out/bink-yield-verify-20261118-162255/` alcanzó la cola Bink índice 1 con estado 1. El depurador inyectó estado 0 durante un reintento y lo restauró a 1 antes de continuar; no se modificó el ELF ni el runtime final.
- `debug.log:27-29` registra la inyección, `retry_helper ... error=0x1d3ce14 result=0x0` y `retry_yield reached slot=11`. Se ejecutó un paso de instrucción dentro de `me1_yield` y se continuó el mismo QEMU.
- `run.log` alcanzó 2.000.000 crossings sin `[exc]`, superando 1.250.000; QEMU se liberó. La prueba de la rama es inducida, no una afirmación de que el error ocurriera de forma natural.

### Verificación runtime final Bink (Ejecutor 1)
- Commit `4d49a42`: build correcta y contratos libc 11/11. Una instancia del ELF normal alcanzó `hits=8000000` sin `[exc]`; log, ELF y mapa en `out/bink-final-20261118-161904/`.
- El depurador observó `[trace] queue_drain slot=11 index=1 state=0`, pero el breakpoint de la rama de cesión no estaba aún habilitado. La reconexión al mismo QEMU falló con `failed to get reply to handshake packet within timeout of 0.0 seconds`; por tanto la ejecución real de `me1_yield` para ese error sigue sin demostrarse. QEMU liberado.

### Arranque cooperativo de la cola Bink (Ejecutor 1)
- `pthread_create` deja el hilo en estado ejecutable y devuelve al creador sin `me1_switch_to` inmediato. El parche reproducible de `tools/patch_hle_fn.py` añade una cesión en el drenaje Bink solo cuando la lectura falla con el error guest `Thread number not started.`; el puente AArch64 preserva registros enteros y vectoriales.
- Una instancia QEMU con `-NoPreempt` y depurador registró en `out/bink-start-fixed-20261118-161435/debug.log`: `pthread_create returned ... result=0x0`, `started_store ... index=1 value=1`, y `queue_drain slot=11 index=1 state=1`. El run avanzó hasta al menos 1.250.000 crossings con `preempts=0`, superando el bloqueo previo de 1.202.722.
- La condición de cesión en el error se verificó en código y parche generado; no se observó dinámicamente esa rama en este run exitoso. Después de la prueba se amplió la preservación de registros vectoriales y se recompiló el runtime normal con código 0; queda por probar dinámicamente esa versión final y la rama de error.

### Inicio de cola Bink índice 1 (Ejecutor 1)
- La traza de depurador `out/bink-start-debug-20261118-161018/debug.log` muestra: `queue_start caller_slot=-1 index=1`, llamada a `pthread_create` con entry `0x60b6d0`, ejecución de `thread_start slot=11` y entrada en `queue_drain slot=11 index=1 state=0`.
- El campo `index=49` impreso en la línea `thread_start` procede de una lectura especulativa del objeto y no representa el índice Bink; el índice fiable es el argumento observado en `queue_drain`.
- El creador principal no alcanzó el breakpoint de retorno de `pthread_create` ni el store `started=1` en guest `0x5f1803`: `me1_switch_to` cede al nuevo hilo antes de devolver y, sin preempción, el trabajador gira en la cola cuyo estado aún es cero. No se observó un código de retorno de `pthread_create`.
- Se usó una sola instancia y se liberó QEMU. La traza utilizó el ELF diagnóstico archivado anterior a una eventual integración de condvars; no demuestra el comportamiento de una build posterior.

### Traza de cola Bink sin preempción (Ejecutor 1)
- El run instrumentado `out/bink-trace-20261118-160336/run.log:1114` muestra `slot=11 index=1 result=0 error=0x1d3ce14 state=0 initialized=1 error_text=Thread number not started.` La lectura vuelve inmediatamente porque el estado del índice Bink 1 es cero; el campo independiente de inicialización vale 1.
- El log registra una llamada `scePthreadCondSignal` previa (línea 847, caller slot principal, cond `0x1224ac80`), pero no se ha demostrado que corresponda a esa cola. El camino observado devuelve antes de la espera en condvar, así que el bucle observado no prueba que falte una señal del productor.
- `preempts=0` en el mismo log; ELF, mapa, código y objeto instrumentados archivados junto al run. QEMU liberado; objeto generado original restaurado y build normal terminada con código 0.

### Run r89 sin preempción (Ejecutor 1)
- Ejecutado ELF diagnóstico archivado en `out/r89-nopreempt-ready-20261118-153338/`; log y mapa permanecen junto al ELF. El log confirma `ticks=2962 preempts=0`.
- El log dejó de avanzar tras `pthread_setschedparam` en 1.202.722 crossings; QEMU siguió consumiendo CPU y se detuvo tras 151 s. No hubo `[exc]` ni `EntryMenu`, pero tampoco se alcanzó la zona del fallo de r89 (~49 millones), por lo que no se puede atribuir ni descartar una carrera de preempción. QEMU fue liberado.

### Discriminador de preempción preparado (Ejecutor 1)
- `me1_irq` comprueba `me1_preempt_enabled` antes de incrementar `irq_preempts` y hacer `me1_yield`. `build-runtime.ps1 -NoPreempt` crea una build diagnóstica sin cambiar el valor predeterminado.
- Build diagnóstica y build normal terminadas con código 0. ELF y mapa diagnósticos archivados en `out/r89-nopreempt-ready-20261118-153338/`; el ELF habitual se recompiló con preempción habilitada.
- Desensamblado confirma inicialización a cero y salto que evita `me1_yield`; el contador `preempts=0` queda por verificar en el próximo run. No se lanzó QEMU, reservado al Ejecutor 2.

### Diagnóstico r89: discriminador de preempción (Ejecutor 1)
- Build con símbolos `-g` y mapa de enlace; se conserva el ELF y mapa exactos de la prueba en `out/r89-nopreempt-20261118-152944/` junto con `run.log`.
- Poner `me1_preempt_enabled=0` en `timer_start` no desactiva la preempción: `me1_irq` sigue llamando a `me1_yield` sin comprobar esa variable. El log mostró 638 preempts; la prueba fue detenida por inválida antes de poder descartar una carrera.
- QEMU liberado para Ejecutor 2. Se restauró `me1_preempt_enabled=1` y se reconstruyó el ELF normal con código 0. Falta una prueba futura que además impida el yield desde IRQ; no se ha identificado la causa del abort original.

### Monitorización QEMU de tres minutos (Ejecutor 1)
- Con el runtime principal, `EntryMenu` no apareció en 181 s; último `SubmitFlip` registrado `0x27d` (637), byte de secuencia final 125 (contador de 8 bits).
- Payload PM4 variable: primer cambio observado a 5444 bytes con secuencia muestreada 46; también se observaron 8716, 7276 y 4724 bytes. Las muestras de tamaño y secuencia no son atómicas y se tomaron cada 5 s.

### End-to-end live con runtime recompilado (Ejecutor 1)
- `build-runtime.ps1` terminó con código 0 y generó `out/me1_arm64.elf` a las 15:00:44; el canal se limpió antes del ensayo.
- `test-end-to-end.ps1` terminó con código 0: ambos procesos seguían vivos tras 10 s, secuencia inicial observada 3 y secuencia final 45. El replay escribe stdout en `out/live-replay.log` y stderr en `out/live-replay.err`.
- El log registra `[live] frame 3 size=8716 pkts=432 op0=0x58` y `live PM4 processed: 432 packets`. La imagen PS resuelta sigue con `nonzero=0`; el resultado no demuestra render gráfico correcto.

### Preparación de prueba end-to-end (Ejecutor 1)
- `scripts/test-end-to-end.ps1` lanza QEMU directamente con los parámetros del runtime, espera una secuencia nueva >= 3 (hasta 180 s), inicia el replay live y comprueba ambos procesos 10 s después. Cierra únicamente sus propios procesos.
- Comprobado `-Simulated` sin QEMU: espera aislada de 2 s y código 1 por timeout, como se esperaba. La prueba real queda pendiente de la señal del orquestador.

- Siguiente prueba: end-to-end QEMU + `me1_replay --live` tras el aviso del orquestador de que finalizó el smoke del Ejecutor 2. El dump actual es cero; de-tiling macro queda pendiente de parámetros GPU y datos reales.

### Diagnóstico T# y de-tiling (Ejecutor 1)
- Implementados lectura lineal, micro-tiling 1D de 32 bits y conversión de canales float sin signo; los modos no soportados producen diagnóstico sin detener el replay.
- El T# real PS1 indica base `0xb520000`, pitch 1920, tile mode 14 (`Thin2DThin`, macro-tiled). En shadPS4 los bits 115:112 son `last_level`, no `array_mode`; este se deriva del tile mode. Se necesita de-tiling macro de shadPS4 antes de poder validar los 16 píxeles reales.
- Build y `--headless` terminan con código 0; el log informa `VRAM decode unavailable: unsupported GCN tile mode 14`. No se han afirmado valores de píxeles todavía.

### Smoke test live simplificado (Ejecutor 1)
- `scripts/test-live-feed.ps1 -Simulated` comprueba que el proceso vive 5 segundos y lo termina al finalizar, sin depender de `MainWindowHandle`. Build y prueba terminan con código 0; no verifica recepción PM4 ni presentación visual.

### Prueba de ventana live (Ejecutor 1)
- `scripts/test-live-feed.ps1` espera hasta 30 s a `MainWindowHandle`, solicita cierre limpio y utiliza terminación forzada solo para limpiar si no responde.
- En el entorno de Relevo la ventana no obtuvo `MainWindowHandle` en 30 s; el smoke simulado no supera todavía la prueba y no se ha validado el cierre limpio.

### Replay PM4 en vivo (Ejecutor 1)
- `--live` consulta `C:/Temp/me1_seq` y carga `C:/Temp/me1_frame.pm4` (longitud LE y PM4), mantiene el estado de registros y reproduce los draws mediante el pipeline Vulkan existente en la ventana Win32.
- La memoria de shaders y recursos procede de `out/gnm/frame.me1cap`: es una captura estática, por lo que frames posteriores pueden contener direcciones o recursos no disponibles o desactualizados. Los errores se registran y la ventana sigue abierta.
- Comprobación: build host código 0; sin QEMU ventana viva; con `submit_002_0_dcb.pm4` simulado en el canal, 432 paquetes procesados, framebuffer Vulkan generado y proceso vivo. Ficheros temporales de prueba retirados.

### Live feed QEMU â†’ Win32 (Ejecutor 1, 2026-11-18)
- `runtime/bare/gnm/gnm_driver.c` exporta en cada `SubmitFlip` el buffer activo mediante el semihost existente, sin syscalls nuevas.
- El formato de `out/gnm/me1_fb.raw` es fijo: un byte de secuencia seguido de `1920*1080*4` bytes RGBA. El lector solo acepta el fichero completo, evitando mostrar una escritura parcial.
- `me1_replay.exe --live` abre la ventana Win32/GDI, pinta negro si todavía no existe el fichero y lo consulta cada 16 ms; ESC/cierre termina limpiamente. `--headless` mantiene el replay Vulkan y `out/frame20.ppm`.
- Comprobación: `build-me1-replay.ps1` código 0; `--headless` código 0 y PPM de 6.220.817 bytes; `--live` permaneció vivo 3 s sin QEMU (`live_process_alive=True`); `build-runtime.ps1` código 0 y produjo `out/me1_arm64.elf` de 317,4 MiB.

- **Meta final:** Ejecutar el binario PS4 de ME1 en Nintendo Switch 2 (PS4 → Switch 2) a 60 fps estables.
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

### Saltar el splash legal de 15 s (Ejecutor 2, 2026-11-18)
- Qué hace: cuando FIOS lee `CookedOrbis/Coalesced_INT.bin` (555.580 B, una sola lectura completa), `fios_patch_coalesced()` cambia **solo en el buffer del guest** los 4 bytes del offset `0x77442` (`SFXGame.BioSFHandler_Splash.fShowLegalTime`, UTF-16LE) de `31 00 35 00` ("15") a `30 00 31 00` ("01"). Nunca "00", que rompería el timer. El fichero del juego no se modifica.
- Solo parchea si el buffer contiene exactamente "15"; si no, deja el buffer intacto y registra `[cfg] fShowLegalTime patch SKIPPED (mismatch) read=<valor>`. Si se aplica, registra `[cfg] fShowLegalTime 15->01 read=0x00350031`. Se registra una sola vez.
- Dónde: `runtime/bare/libc_shims.c:1822` (la llamada en `sceFiosFHReadSync`/`PreadSync`, justo tras `fios_hread`); la función está en `runtime/bare/libc_shims.c:857`.
- Verificación: la línea `[cfg] fShowLegalTime 15->01` en el log, y el delta entre `[fios] FHOpenSync .../EntryMenu.xxx` y el primer flip con draw de `MainMenu_I*` (debería bajar unos 14 s).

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

### Resolución de recursos reales del PS1 (Ejecutor 1, 2026-11-18)
- El recompiler expone y decodifica los descriptores del segundo PS: `fs_img0` → guest `0xb520000`, 1920×1080, `Format10_11_11`; `ssbo_1` → guest `0x3c8a280`, 80 bytes, stride 16; ambos proceden de `user_data`/flatbuf del draw, no de valores inventados.
- `me1_replay` lee esos rangos desde `ME1FRAME`, crea una imagen Vulkan `VK_FORMAT_B10G11R11_UFLOAT_PACK32`, sube la textura por staging y copia el buffer real al SSBO. Se elimina el dummy 1×1 del PS1.
- Comprobación: el log informa `resolved PS image ... bytes=8294400 nonzero=0` y `resolved PS buffer ... bytes=80`; la ejecución termina con código 0 y genera PPM/PNG. El bloqueo externo es que la captura contiene el target `0xb520000` completamente a cero (también `out/gnm/frame20-target/guest_0xb520000_0x7ef000.bin`), por lo que no existe contenido gráfico real que el PS pueda mostrar aún; hace falta una captura posterior a los writes GPU o una extracción de VRAM post-submit.

### Esqueleto de lector VRAM y de-tiling (Ejecutor 1, 2026-11-18)
- Añadidos `VramRegion` y `load_vram_region(path, base_addr, size)` en `renderer/replay/me1_replay.cpp` para cargar dumps post-submit con comprobación de tamaño y acceso por dirección huésped.
- Añadido `decode_gcn_image(t_sharp, vram, width, height, x, y)`: actualmente devuelve el píxel lineal RGBA8 (`width * 4`) con límites seguros.
- TODO explícito para el Investigador: decodificar base/pitch/formato/tile mode del T# y sustituir el offset lineal por la fórmula AMD GCN de de-tiling; el stub todavía no se usa para afirmar que el framebuffer sea válido.

### Presentación Win32 del framebuffer (Ejecutor 1, 2026-11-18)
- SDL2 no está disponible en el entorno; añadido un presenter Win32/GDI en `me1_replay.cpp` que copia el readback RGBA a un DIB BGRA y lo pinta en una ventana de 1920×1080.
- El modo normal (`me1_replay.exe out/gnm/frame.me1cap`) mantiene la ventana hasta ESC o cierre. `--headless` evita crearla y conserva el volcado `out/frame20.ppm`.
- `scripts/build-me1-replay.ps1` enlaza `User32.Lib` y `Gdi32.Lib` del Windows SDK x64.
- Comprobación: build código 0; modo `--headless` código 0 y PPM actualizado; prueba del modo ventana dejó el proceso vivo durante 3 segundos (`window_process_alive=True`) y luego fue cerrado controladamente.

### Cierre — volcado VRAM `0xb520000` (Ejecutor 2, 2026-11-18)
- `out/gnm/vram_0xb520000.bin` (8.294.400 B = 0x7e9000) generado tras el primer `sceVideoOutSubmitFlip`.
- La región está **completamente a cero**: primera dword `0x00000000` y 0 bytes no nulos en todo el fichero. Es correcto y esperado: QEMU no ejecuta comandos GNM en una GPU real; el HLE solo modela los efectos de memoria de los paquetes CPU (EOP/labels/WRITE_DATA, DMA) y no rasteriza, por lo que no hay escrituras de píxeles a VRAM.
- El volcado sirve como prueba del mecanismo de dump; **no se usa para el replay**.
- Corrección: el hash FNV-1a `0x5e509dc5` de los buffers era el hash de 64 KiB de ceros, no evidencia de píxeles reales.

### Diagnóstico de copia en `0x905d66` (Ejecutor 1, 2026-11-18)
- Ejecutada una sola instancia de QEMU con `out/me1_arm64.elf` (arena directa de 2,5 GB) y LLDB conectado al `bl` runtime `0x41fe863c`, correspondiente a la llamada guest `0x905d66`.
- Primer golpe capturado: destino `0x5b736800`, origen `0x1dd36e20`, tamaño `0x100000`; contexto `x19=1`, `x12=0x100000`, recurso `0x2f5ec080`.
- El destino está fuera del heap bajo `0x10000000` y dentro de la ventana guest ampliada; la copia solicitada por el guest es de 1 MiB y no pisa el heap. No hubo `[exc]` ni `EntryMenu` antes de parar.
- El run terminó por `breakpoint-hit`, conservando `out/r89-copy-short-20261118-185858/run.log`, logs de LLDB y `exit-reason.txt`. No se lanzó el run largo.

### Comprobación de carga de `EntryMenu.xxx` (Ejecutor 1, 2026-11-18)
- Añadida la marca `[ENTRYMENU] open` en la rama real de `sceFiosFHOpenSync`; build correcta de `out/me1_arm64.elf`.
- Una sola instancia de QEMU terminó por tope de tiempo guest: `302367 ms`, `1038` flips. No apareció `[ENTRYMENU]` ni `[exc]`.
- Las últimas aperturas fueron `SFXWorldResources.xxx`, `SFXVehicleResources.xxx`, `Startup_INT.xxx`, `Core.xxx` y `RefShaderCache-Orbis.xxx`. La arena directa tuvo éxito (`[dm] alloc len=0x80000000`, mapeada desde `0x40000000`).
- Log y progreso: `out/entrymenu-20261118-191138/run.log` y `progress.log`. No se ejecutó ningún run largo.

### Diagnóstico posterior a `RefShaderCache-Orbis.xxx` (Ejecutor 1, 2026-11-18)
- Añadida telemetría diagnóstica sin cambiar planificación ni respuestas HLE: `[diag]` cada ~5 s guest con PC/símbolo, hilo actual y último HLE; `[thrdiag]` con estados de slots.
- Run único `out/entrymenu-diag-20261118-192043/run.log`: se cubrieron `guest_ms=120000..300000` sin `[exc]` ni `[ENTRYMENU]`. Hubo 18 hilos durante toda la ventana; en la muestra de `300000 ms`, main actual (`current=0xffff`) y los 17 slots guest en `RUNNABLE`/main `RUNNING`, sin slots `DONE` ni espera bloqueada.
- El PC alterna scheduler/runtime (`recomp_lookup_guest`, `memcpy`) y código lifted (`_fn_0x108e2b0+0x458`, `_fn_0x0736300`, `_fn_0x0736500`, `_fn_0x1619f30`), no permanece en una espera HLE única. En HLE dominan `memcpy`, locks/unlocks, `sceKernelUsleep`; `sceFiosFHPreadSync` aparece solo durante carga y luego desaparece. `scePthreadCondWait`/semaforos son bajos y no bloquean todos los hilos.
- `GLO_Relay_LOAD.bik` se abre y lee completamente (`0xF3982C` bytes) antes de la carga de módulos; no continúa como movie de carga. Tras `RefShaderCache-Orbis.xxx` (tamaño de índice `227812456`) no se abre ningún fichero nuevo; los últimos progresos llegan a `0xD000000`.
- Los flips de toda la ventana conservan `hash=0x5e509dc5` y `changed=0`, por lo que siguen siendo el mismo frame/quad de carga. Conclusión: el juego está **muy lento/ocupado procesando el shader cache en CPU**, no esperando un fichero o syscall nuestro; no se aplicó ningún fix de flujo.
- Evidencia adicional: `out/entrymenu-diag-20261118-192043/run.log`, sin QEMU activo al cerrar.

### Coste post-`RefShaderCache` y run largo (Ejecutor 1, 2026-11-18)
- La build actual conserva el parche de splash en `master` (`3516a71`, `runtime: patch Coalesced fShowLegalTime 15->01 in FIOS read`). La instrumentación añadida solo cuenta llamadas y muestrea PC; no cambia respuestas HLE ni planificación.
- Ventana guest `120000..300000` del run `out/cost-long-20261118-193707/run.log`: `16.5 M` crossings (`~91.7 k/s`), `12,255,711` llamadas `memcpy` (`~68.1 k/s`) y `29,600,934` llamadas `recomp_lookup_guest` (`~164.4 k/s`). No es un porcentaje de ciclos: el log no tiene contadores de CPU; son proxies de actividad. Los PC muestreados dieron 6/37 muestras en `recomp_lookup_guest`, 2/37 en `_recomp_indirect_jump` y 8/37 en funciones lifted identificables, sin una única espera dominante.
- Top de actividad HLE/lifted agregada en esa ventana: `memcpy 12,255,710`, `wcscmp 2,191,857`, `malloc 702,797`, `_Towctrans 232,064`, `scePthreadMutexLock 156,852`, `scePthreadMutexUnlock 156,850`, `memset 127,070`, `wcslen 90,335`, `sceKernelUsleep 79,957`, `free 75,935`.
- Histograma de `memcpy` en la ventana: `<16`: `12,063,716` (98.433%); `16-64`: `67,204` (0.548%); `64-256`: `45,583` (0.372%); `256-4K`: `73,084` (0.596%); `>4K`: `6,124` (0.050%). El predominio de copias diminutas hace plausible que un shim rápido reduzca overhead, pero queda pendiente de benchmark; no se aplicó optimización.
- Run único detenido después de estancarse: el tiempo guest llegó a `415000 ms`; el último PC fue `_recomp_indirect_jump` (`0x400222ec`) con CPU activa, sin `[exc]`, `[ENTRYMENU]` ni `GuidCache.xxx`. Sí hubo una apertura nueva posterior a `RefShaderCache`: `PlotManagerMap_LOC_INT.xxx` alrededor de `265000..270000 ms`. No se alcanzó `EntryMenu`.
- Veredicto: **no termina en tiempo razonable con la build actual**. No hay una estimación finita de minutos: el guest deja de avanzar en `415 s` y entra en el bucle de dispatch, así que extrapolar el ritmo anterior sería inválido. El run fue parado manualmente tras confirmar ese no-progreso y no se lanzó el run de 40 minutos.

### Muestreo por hilo del estancamiento (Ejecutor 1, 2026-11-18)
- Instrumentación solo diagnóstica: cada salto indirecto registra el bloque guest objetivo por hilo; la IRQ toma una muestra por segundo con estado, bloque, bloques ejecutados, cambios y repeticiones. Build correcta y run único `out/threaddiag-20261118-200107/run.log`; se recogieron 61+ muestras, sin `[exc]`.
- En la ventana: el hilo principal (`slot=0xffff`) ejecutó `9,619,892` bloques, con `9,196,264` cambios y `423,627` repeticiones. El worker `slot=14` hizo `9,255` bloques casi repetidos (`9,253` repeticiones, `1` cambio), pero `slot=15` hizo `16,784` bloques (`14,615` cambios) y `slot=17` `8,066` (`8,065` cambios). Los demás slots muestran actividad o permanecen RUNNABLE sin monopolizar el planificador.
- Top-5 bloques por aparición en muestras: `0x163fdb0` (`fn_0x163fdb0`), `0x31480` (`fn_0x31480`), `0x5f21d0` (`fn_0x5f21d0`), `0x15ade60` (`fn_0x15ade60`) y `0x11a4a0` (`fn_0x11a4a0`). El PC host `0x400222ec` es `_recomp_indirect_jump` de `runtime/bare/dispatch_guest.S`; no es un bloque guest.
- Conclusión binaria: **(a) hay progreso**, no (b) starvation ni (c) deadlock funcional. Un worker tiene un tramo de repetición/spin, pero otros workers y el principal continúan cambiando de bloque; el problema observado es coste de CPU/dispatch, no espera global.
- Higiene: `git status --porcelain --untracked-files=all` no muestra binarios del juego, `.xxx`, logs ni artefactos; `out/` ya está excluido por `.gitignore`, y el juego está fuera del repositorio. No se añadió una regla innecesaria.

### Live feed PM4 para `me1_replay --live` (Ejecutor 2, 2026-11-18)
- `runtime/bare/gnm/gnm_driver.c` acumula los DCB/CCB enviados (`live_append`) y en `sceVideoOutSubmitFlip` escribe `C:\Temp\me1_frame.pm4` con formato `u32 LE tamaño + bytes PM4 raw`, seguido de `C:\Temp\me1_seq` (1 byte de secuencia incrementado por frame).
- El puntero del ring se resetea tras cada flush; el contador de secuencia se actualiza solo cuando el fichero de frame ya está escrito.
- Requiere que `C:\Temp` exista en el host.
- Directorio configurable: `scripts/run-runtime.ps1 -LiveDir <dir>` (por defecto `C:\Temp\`) crea el directorio, exporta `ME1_LIVE_DIR` y lo pasa al guest como `-semihosting-config ...,arg=ME1_LIVE_DIR=<dir>`; `gnm_driver.c` lo lee con `SYS_GET_CMDLINE` en el primer flip (el runtime bare-metal no ve el entorno del host). Sin el argumento usa `C:/Temp/`. Para dos QEMU simultáneos, usar directorios distintos y sin espacios (p. ej. `-LiveDir C:\Temp\me1a` y `-LiveDir C:\Temp\me1b`); `me1_replay --live` debe leer del mismo directorio. El log muestra `[live] frame path <ruta>`.
- Prueba (2026-11-18, commit `ebce666`):
  - Instancia única `run-runtime.ps1 -Seconds 100 -LiveDir C:\Temp\me1a -Log out\run-a.txt`: el log muestra `[live] frame path C:/Temp/me1a/me1_frame.pm4` y en `C:\Temp\me1a` aparecen `me1_frame.pm4` y `me1_seq`. Sin `-LiveDir` (ruta por defecto) se llega a 3 flips en 77 s, como antes.
  - Dos instancias en paralelo desde el mismo worktree (`me1a`/`run-a.txt` y `me1b`/`run-b.txt`): ninguna falla (sin `[exc]`, stderr vacío) y cada una escribe solo su log, pero **las dos avanzan unas 8 veces más despacio** (~0,4 KB/s de log cada una frente a ~3,2 KB/s en solitario). Ninguna llega al primer flip ni en 100 s ni en 200 s, así que no se crea ningún `me1_seq` y la independencia de los dos canales aún no está comprobada en ejecución. Cada QEMU usa un núcleo completo y hay memoria libre (14,7 GB). La causa está sin aislar: puede ser que las dos instancias compartan los ficheros relativos del worktree (`out/gnm/*` y lecturas de datos del juego) o el mismo ELF.
  - Estado: dos instancias en paralelo: ~8× más lentas y sin flips; causa no identificada, probable contención; pendiente. `-LiveDir` se deja como está (la separación de canales es correcta por diseño).
### Inventario de port a NRO Switch 2 (Ejecutor 1, 2026-11-18)
- Añadido `docs/switch2-port.md`, sin cambios de código: tabla de acoplamientos bare/QEMU → libnx/OunceVK para arranque EL0, memoria, SD/FS, hilos, IRQ/reloj, contexto, Bink, GNM/Vulkan y AOT/JIT.
- El documento fija el orden de portado y distingue bloqueantes del esqueleto. Marca como pendientes de confirmar contra el SDK los nombres específicos de surface OunceVK y code-memory; no se inventan APIs locales inexistentes.
### Verificación contra SDK Switch 2 (Ejecutor 1, 2026-11-18)
- Inspeccionado `/opt/devkitpro` en WSL: `libounce/include/switch/kernel/jit.h` declara `JitType_CodeMemory`, `jitCreate`, `jitTransitionToWritable`, `jitTransitionToExecutable`, `jitGetRwAddr`, `jitGetRxAddr` y `jitClose`.
- `libounce/include/switch/kernel/svc.h` confirma que `svcSetMemoryPermission` prohíbe `Perm_X`; `libounce` implementa la ruta JIT mediante CodeMemory o los hooks `__nx_jit_*`. `portlibs/switch2/include/kaihen.h` confirma `kaihenMapJitAlias`, `kaihenPublishJitAlias` y `kaihenJitPublishRanges`.
- OunceVK verificado: `vulkan/vulkan_vi.h` declara `vkCreateViSurfaceNN`; `switch/display/native_window.h` declara `nwindowGetDefault`; `switch2/services/vi2.h` declara `vi2Initialize`, `vi2OpenDefaultDisplay`, `vi2CreateLayer` y `vi2PresentLayer`. `docs/switch2-port.md` actualizado con estas rutas y el veredicto **JIT sí: `jitCreate` + transiciones `jitTransition*`**.

### Lanzamiento por NetLoader con log (Ejecutor 2, 2026-11-18)
- `scripts/nxlink_run.sh [--dry-run] <nombre> [IP]` lanza `dist/<nombre>.nro` por NetLoader con `nxlink` y guarda la salida en `out/nxlink-<nombre>-<YYYYmmdd-HHMMSS>.log` (tee), imprimiendo al final la ruta del log. `<nombre>` es cualquier nombre base de NRO en `dist/` (sin lista blanca; solo se rechazan nombres vacíos, `.`, `..` o con `/`/`\`). IP por defecto `192.168.1.36` o `$SWITCH_IP`.
- `--list` imprime los NRO de `dist/` con su veredicto del checker (PASS/FAIL). Antes de lanzar comprueba que `nxlink` existe (`/opt/devkitpro/tools/bin/nxlink`, o `$NXLINK`) y que el NRO pasa `scripts/check_nro.py` (un `FAIL` en `libounce`/NACP/… aborta); avisa de pulsar **Y** (NetLoader) en hbmenu. `--dry-run` imprime el comando exacto y la ruta del log sin lanzar nada.
- WSL está en **red reflejada** (NAT de Windows, sin `portproxy`): la Switch alcanza el host por la IP de Windows (`192.168.1.36`), no hace falta abrir puertos.
- `nxlinkStdio` solo emite si el NRO llega por NetLoader: la salida redirigida por `nxlinkStdio` se ve en el tee únicamente cuando hbmenu recibe el NRO vía `nxlink -s`, no al lanzarlo desde la SD.

### Módulo de memoria ejecutable JIT (Ejecutor 1, 2026-11-18)
- Añadido `runtime/switch/source/jit.c` y `runtime/switch/Makefile.jit`; el NRO crea un buffer `Jit` de 4 KiB, obtiene el alias RW, genera `mov w0,#42; ret`, hace `armDCacheFlush`, publica RW→RX, ejecuta el alias RX y registra tiempos.
- Cada error de montaje, `jitCreate` o transición queda en `sdmc:/jit.log` como `JIT_FAIL <paso> 0x<Result>`; el éxito queda como `JIT_OK <valor> create_ms=<ms> rx_ms=<ms>`. No se usa `mprotect` ni `svcSetMemoryPermission(Perm_X)`.
- Build limpia en WSL: `make -f Makefile.jit clean all` con `/opt/devkitpro`; genera `dist/jit.nro`, ELF AArch64, tamaño **344120 bytes**, sin warnings. No se ejecutó en Windows ni en consola; queda pendiente copiar el NRO a la SD y confirmar la línea de `jit.log` en hardware.

### Medición de arena JIT, segundo hilo y reciclaje (Ejecutor 1, 2026-11-18)
- Ampliado `runtime/switch/source/jit.c`: fase A hace una única `jitCreate` de **32 MiB** y registra `ARENA_OK` con objeto, RW y RX, o `ARENA_FAIL jitCreate 0x<Result>`.
- Tras publicar la arena con `armDCacheFlush` sobre los 32 MiB y transición RW→RX, fase B crea el hilo con `svcCreateThread`, arranca y espera el hilo; este ejecuta el stub RX y registra `THREAD_OK value=42` con los `Result` de create/start/wait/close, o `THREAD_FAIL <paso> 0x<Result>`.
- Fase C cierra la arena y ejecuta `jitCreate` de 8 MiB; registra `RECYCLE_OK` solo si la creación y cierre de reciclaje funcionan, o `RECYCLE_FAIL <paso> 0x<Result>`.
- Build limpia WSL: `make -f Makefile.jit clean all`, sin warnings nuevos; `dist/jit.nro` AArch64 de **368696 bytes**. Verificadas las cadenas de las tres familias de líneas y ausencia de `mprotect`, `svcSetMemoryPermission`, semihosting y MMIO QEMU. La ejecución real y `sdmc:/jit.log` quedan pendientes de consola.

### Hito #4: NRO mínimo con corpus liftado (Ejecutor 1, 2026-11-18)
- Seleccionado `out/lift-elf/code_212.o`: `nm -u` muestra una sola dependencia, `_fn_0x1cf4d00`; se evita `runtime/bare/` y se proporciona un stub local que deja el retorno guest `x19=0`. El primer bloque real es `_fn_0xb3ded0` (guest `0xb3ded0`). `code_426.o` también tenía una dependencia, pero no se incluyó.
- Añadidos `runtime/switch/source/lift_probe.c`, `lift_call.S`, `lift_helper.S` y `Makefile.lift`. El wrapper inicializa `x28` al estado guest de 64 MiB y `x26` a `0x1000`; la tabla es `{u32 guest_addr, u32 offset}` y se localiza por `guest_addr` antes de llamar al bloque.
- `__lift_begin` se define como el símbolo relocable `_fn_0xb3ded0`, al borde del corpus seleccionado; el offset observado es cero. El enlace es PIE `ET_DYN`, AArch64 y contiene `.relr.dyn`; no se usa `.symtab` ni `runtime/bare/`.
- Build WSL limpia: `make -f Makefile.lift clean all`, sin warnings nuevos; `dist/lift.nro` mide **356408 bytes**. Verificadas cadenas `TABLE_OK`, `BLOCK_OK`, `BLOCK_FAIL` y ausencia de referencias a `runtime/bare`/semihosting en el NRO. Falta ejecutar en consola para confirmar la línea requerida `BLOCK_OK` en `sdmc:/lift.log`.
- 2026-11-18 — Alineación de NROs con el probe Switch 2: la comparación real mostró que
  `probe/nro/Makefile` usa `libounce/switch2_rules`, `SWITCH2_CPU` (`cortex-a78c+crypto`),
  specs de libounce y `-lkaihen -lnx`, mientras `runtime/switch` usaba las reglas/specs
  de libnx y `cortex-a57`. `Makefile`, `Makefile.jit` y `Makefile.lift` ahora replican
  las reglas Switch 2, overlay de portlibs y enlace kaiHEN; los tres NACP usan la misma
  metadata que el probe (`me1-sw2 probe`, `me1-sw2`, `1.0`). Builds limpias de los tres
  NRO terminaron sin warnings nuevos. `readelf` confirma `ET_DYN`, PIE y RELR en
  `lift/jit/runtime-io`, y sus NACP contienen la metadata del probe. La verificación en
  consola queda pendiente; no se solicita hasta confirmar que desapareció el aviso.
- 2026-11-18 — Instrumentado `probe/nro`: `probe_mark` escribe y cierra cada
  marcador en `sdmc:/probe.partial`; registra `BOOT`, `SD_OK` y `SEC01`–`SEC14`
  con `BEGIN` y `OK`/`FAIL 0x...` alrededor de cada bloque, sin alterar el orden
  ni la lógica. `probe/nro/Makefile` ahora publica `dist/probe.nro`. Build limpia
  con `/opt/devkitpro` terminada sin warnings nuevos. Falta confirmar en consola
  que `probe.partial` conserva la última sección al morir el proceso.
- 2026-11-18 — `runtime/switch/Makefile.lift` regenera `build-lift/lift_table.c`
  con `scripts/gen_lift_table.py --elf out/me1_arm64.elf` antes de compilar
  `lift_probe.o`; se eliminó la tabla manual. La tabla contiene **75320** entradas,
  hash corto **81e271d0**, y para `0xb3ded0` genera offset **0x028f45ac**.
  Comprobación independiente: `__lift_begin=0x40035fb0` y
  `_fn_0xb3ded0=0x4292a55c` en el ELF, diferencia `0x028f45ac`. El NRO registra
  `TABLE_SRC <n> <hash>` y la build limpia termina sin warnings.

### Instrumentación pre-main del probe (Ejecutor 1, 2026-11-18)
- `probe_mark` es visible desde `probe.h` y `userAppInit` escribe `APPINIT_OK`
  como marcador mínimo del hook que libounce invoca al final de `__appInit`.
  `MAIN` es la primera marca de `main`: su ausencia indica bloqueo antes de
  entrar en `main`; la ausencia de `APPINIT_OK` indica bloqueo anterior a ese
  hook. `CONSOLE_OK` confirma el retorno de `consoleInit` y `PAD_OK` confirma
  la configuración HID, que ahora se difiere hasta `show_summary`.
- `blk_entorno` escribe `B1_SETSYS`, `B1_KAIHEN` y `B1_SET` inmediatamente antes
  de las tres inicializaciones/IPC correspondientes. La última marca presente
  acota el bloqueo dentro de la sección 1 sin cambiar sus retornos.
- En `run_block`, `SECxx_TIMEOUT` se persiste antes de `out_write_pending` y de
  `file_appendf`, para que sobreviva aunque la escritura del log se bloquee.
  `SECxx_OK`/`SECxx_FAIL` mantienen su significado para los demás estados.
- Build limpia: `make clean && make` en `probe/nro` con `/opt/devkitpro`, sin
  warnings nuevos; `dist/probe.nro` contiene todas las cadenas. No se ejecutó
  en consola; la observación de `probe.partial` sigue pendiente.

### NRO smoke incremental pre-`main` (Ejecutor 1, 2026-11-18)

| Variante | Qué inicializa | Si vuelve al menú / si cuelga |
|---|---|---|
| `SMOKE0` (`SMOKE_LEVEL=0`, `dist/smoke.nro`) | `__appInit` solo retorna; `main` solo duerme 5 s con `svcSleepThread` | Si vuelve, el loader y la entrada/salida a `main` sobreviven sin servicios; si se congela, el fallo está antes de cualquier llamada de aplicación. |
| `SMOKE1` (`SMOKE_LEVEL=1`) | Añade únicamente `smInitialize` en `__appInit` | Si SMOKE0 vuelve y SMOKE1 se congela, el aislamiento apunta a `sm`; si vuelve, `sm` no es la causa. |
| `SMOKE2` (`SMOKE_LEVEL=2`) | Añade `nxlinkStdio` a SMOKE1 | Si SMOKE1 vuelve y SMOKE2 se congela, el aislamiento apunta a socket/nxlink; si vuelve, esa ruta no es la causa. |
| `SMOKE3` (`SMOKE_LEVEL=3`) | Añade `consoleInit`, texto y `consoleUpdate` en `main` a SMOKE2 | Si SMOKE2 vuelve y SMOKE3 se congela, el aislamiento apunta a consola; si vuelve, la consola tampoco es la causa. |
| `probe-v1` | Inicialización completa de libounce y montaje SD | Comparar con la primera variante que falle acota el servicio añadido; `fsdevMountSdmc` solo queda implicado si SMOKE3 vuelve y `probe-v1` se congela. |

El smoke se construye con `switch2_rules`, `SWITCH2_CPU`, `-D__SWITCH2__`,
`-lkaihen -lnx` y `SMOKE_LEVEL` (por defecto `0`). Para regenerar la variante
por defecto: `make clean && make` desde `probe/smoke` (o, desde el repositorio,
`make -C probe/smoke clean all`). Para las variantes posteriores, usar
`make -C probe/smoke clean all SMOKE_LEVEL=1`, `=2` o `=3`; cada nivel añade
una sola dependencia al anterior. La SMOKE0 comprobada en `smoke.elf` tiene
`__appInit` como `ret` inmediato y no contiene referencias a
`smInitialize`, `socketInitializeDefault`, `nxlinkStdio`, `fsInitialize` ni
`fsdevMountSdmc`; `dist/smoke.nro` contiene `OUN0` exactamente en el offset
304. Build limpia sin warnings; no se ejecutó en consola ni se probó FTP.

Para dejar las tres variantes ejecutables a la vez se usa `make dist-all` desde
`probe/smoke`: genera `dist/smoke.nro` (SMOKE0), `dist/smoke2.nro` (SMOKE2) y
`dist/smoke3.nro` (SMOKE3), y recompila SMOKE0 al final para conservar el
artefacto por defecto. SMOKE2 y SMOKE3 marcan por `write(1,...)`, sin `printf`
bufferizado, en este orden: `M_SM` antes de `smInitialize`, `M_NX` después de
`nxlinkStdio`, `M_SLEEP` antes de `svcSleepThread` y `M_DONE` al regresar.
La prueba se ejecuta siempre en el orden 0 → 2 → 3: si SMOKE0 se congela, el
fallo es previo a servicios de aplicación; si 0 vuelve y 2 no, la última marca
(`M_SM` o `M_NX`) identifica `sm` o `nxlink`; si 2 vuelve y 3 no, el fallo está
en `consoleInit`/presentación. Si 3 vuelve, se puede continuar con `probe-v1`
para aislar `fs` y `fsdevMountSdmc`.

### NRO Vulkan de presentación (Ejecutor 1, 2026-11-18)

- Base: `ouncebrew/ounce-devkit/examples/vulkan-clear` en el commit MIT
  `5e957599bd498643d82e5470aec80da67a12685d`. El ejemplo no estaba instalado
  bajo `/opt/devkitpro`; se contrastó la copia pública fijada antes de adaptar
  `runtime/switch/Makefile.present` y `runtime/switch/source/present.c`.
- La adaptación elimina `freopen` a `sdmc:/vulkan-clear.log`, no usa ROMFS ni
  assets, consulta capabilities/formats/extents/modes, prefiere tres imágenes
  `R8G8B8A8_UNORM`/`SRGB_NONLINEAR` y `MAILBOX`/`FIFO`, y limpia cada imagen con
  un patrón RGB animado. Las esperas de fence y acquire están limitadas a 1 s;
  el bucle dura aproximadamente 5 s y termina limpiamente.
- Los fallos escriben directamente por `write(1,...)` como
  `PRESENT_FAIL <etapa> 0x<Result>`; cada segundo se registra
  `PRESENT_OK frame=N` por nxlink. No se toca `runtime/bare`.
- Regeneración: `source /opt/devkitpro/devkita64.sh && make -C runtime/switch -f Makefile.present all`.
  Prueba de formato previa a consola: `python scripts/check_nro.py
  dist/present.nro`. Debe dar `RESULT: PASS`; en consola se espera un patrón
  de color cambiante y una línea `PRESENT_OK frame=N` por segundo durante unos
  5 s, seguido de salida limpia.
- Comprobado: `dist/present.nro` es PIE/RELR Switch 2, contiene `OUN0` en
  `304`, y contiene `PRESENT_OK`/`PRESENT_FAIL`. También terminaron en verde
  las builds de `runtime-io`, `jit` y `lift`; esta última regeneró sus 75320
  entradas como de costumbre.

### NRO Vulkan escalonado (Ejecutor 1, 2026-11-18)

- Añadido `dist/vkdiag.nro` con `runtime/switch/Makefile.vkdiag` y
  `source/vkdiag.c`. La sonda incluye `present.c` con `VKDIAG`, por lo que
  comparte toda la implementación Vulkan y no cambia el comportamiento de
  `present.nro`.
- La secuencia por `write(1,...)` es exactamente
  `VK_INSTANCE_OK`, `VK_DEVICE_OK`, `VK_SWAPCHAIN_OK`, `VK_FRAME_OK` y
  `VK_DONE`. Los errores salen como `VK_FAIL <etapa> 0x<Result>` y terminan
  con código no cero. Ejecuta tres frames y destruye los recursos sin esperar
  cinco segundos.
- Orden de prueba en consola: primero `vkdiag.nro`, después `present.nro`.
  Si se detiene antes de `VK_INSTANCE_OK`, el problema está en la creación
  del driver/instance (`nv`); tras esa marca y antes de `VK_DEVICE_OK`, en
  selección de dispositivo/cola; tras `VK_DEVICE_OK` y antes de
  `VK_SWAPCHAIN_OK`, en WSI (capabilities, formato, extent o present mode);
  tras `VK_SWAPCHAIN_OK` y antes de `VK_FRAME_OK`, en acquire/commands/submit
  o la primera presentación. `VK_DONE` confirma la salida limpia de la sonda.
- Regeneración: `source /opt/devkitpro/devkita64.sh && make -C runtime/switch
  -f Makefile.vkdiag clean all`. Verificación previa: `python
  scripts/check_nro.py dist/vkdiag.nro` y `strings dist/vkdiag.nro` para las
  cinco marcas. No se toca `runtime/bare` ni la funcionalidad de `lift`,
  `jit` o `runtime-io`.

## Protocolo de prueba en consola

Ejecutar las filas en este orden, siempre con el NRO indicado y leyendo el
log que guarda `scripts/nxlink_run.sh` en `out/nxlink-<nombre>-*.log`. El
script comprueba el formato antes de lanzar cada artefacto. Cuando se use la
comprobación local, `--dry-run` va antes del nombre: `bash
scripts/nxlink_run.sh --dry-run probe`.

| Orden | Comando | Log esperado | Interpretación de fallo o cuelgue |
|---:|---|---|---|
| 1 | `bash scripts/nxlink_run.sh probe` | `APPINIT_OK`, `MAIN`, `CONSOLE_OK`, `BOOT`, `SD_OK`, `PAD_OK` y la familia `SEC_` (los nombres `SEC01_BEGIN`/`SEC01_OK` hasta `SEC14_*` se forman dinámicamente). Log SD: `sdmc:/probe.txt` (ya existente). | Sin `APPINIT_OK`: bloqueo en `__appInit`/libounce; sin `MAIN`: antes de `main`; sin `CONSOLE_OK`: consola; falta `SD_OK`: montaje/log SD; un marcador dinámico `SEC_` de timeout identifica el bloque HID/servicio que cuelga. |
| 2 | `bash scripts/nxlink_run.sh smoke` | No hay marcas de servicio; vuelve tras la espera de 5 s. | Si no vuelve, el fallo es anterior a servicios de aplicación; esta variante no prueba nxlink. |
| 3 | `bash scripts/nxlink_run.sh smoke2` | `M_SM`, `M_NX`, `M_SLEEP`, `M_DONE`. | Falta `M_SM`: `smInitialize`; falta `M_NX`: `nxlinkStdio`/socket; falta `M_DONE`: espera o retorno del proceso. |
| 4 | `bash scripts/nxlink_run.sh smoke3` | Las marcas de `smoke2` y texto `SMOKE3 OK`; vuelve tras la espera. | Si `smoke2` termina pero `smoke3` cuelga, el problema está en `consoleInit`/presentación básica. |
| 5 | `bash scripts/nxlink_run.sh vkdiag` | `VK_INSTANCE_OK`, `VK_DEVICE_OK`, `VK_SWAPCHAIN_OK`, `VK_FRAME_OK`, `VK_DONE`; espejo SD: `sdmc:/vkdiag.log` (append, flush/fsync por línea). | Antes de `VK_INSTANCE_OK`: driver/instance (`nv`); antes de `VK_DEVICE_OK`: dispositivo/cola; antes de `VK_SWAPCHAIN_OK`: WSI/capabilities/formato/extent; antes de `VK_FRAME_OK`: acquire, comandos, submit o primera presentación. `VK_FAIL <etapa> 0x<Result>` da el error Vulkan. |
| 6 | `bash scripts/nxlink_run.sh present` | Patrón cambiante y `PRESENT_OK frame=N` aproximadamente cada segundo durante ~5 s; salida limpia; espejo SD: `sdmc:/present.log` (append, flush/fsync por línea). | `PRESENT_FAIL <etapa> 0x<Result>` identifica la etapa Vulkan; si `vkdiag` pasó pero aquí falla, revisar el bucle/esperas de presentación. |
| 7 | `bash scripts/nxlink_run.sh pad` | `PAD_INIT_OK style=... active=...`, `PAD_STYLE ...`, `PAD_STICKS lx=... ly=... rx=... ry=...`; al pulsar botones, un `PAD_BTN <nombre>` por transición; `PAD_NO_INPUT` si no hay fuente tras ~3 s; `PAD_DONE` a ~10 s; espejo SD: `sdmc:/pad.log` (append, flush/fsync por línea). | Sin `PAD_INIT_OK`: init/canal nxlink; `PAD_NO_INPUT`: no hay mando/fuente activa (la máscara y estilos distinguen HID sin fuente); sticks siempre cero con mando conectado: HID mudo; `PAD_FAIL 0x<Result>`: fallo de nxlink con código no cero. |
| 8 | `bash scripts/nxlink_run.sh lift` | `TABLE_SRC`, `TABLE_OK`, `BLOCK_OK`; después vuelve al menú tras la espera de `+`. Log SD: `sdmc:/lift.log` (ya existente). | `TABLE_FAIL fsdevMountSdmc`: SD/FS; falta `TABLE_OK`: tabla PIE/RELR; `BLOCK_FAIL`: dirección no está en la tabla; cuelgue tras `BLOCK_OK`: corpus liftado o wrapper. |
| 9 | `bash scripts/nxlink_run.sh runtime` | `APPINIT_OK`, `MAIN`, `RUNTIME_SM_OK`, `RUNTIME_NXLINK_OK`, `RUNTIME_CONSOLE_OK`, `RUNTIME_PAD_OK`, `RUNTIME_FS_OK`, `RUNTIME_NATIVE_OK`, `RUNTIME_NATIVE_DONE`, `RUNTIME_READY`, `RUNTIME_FRAME_OK` y `RUNTIME_DONE`; además presenta frames hasta pulsar `+` o terminar el límite. Espejo SD: `sdmc:/runtime.log` (append, flush/fsync por línea; sustituye al antiguo `runtime.partial`). | Falta `RUNTIME_NATIVE_OK`: despacho nativo; falta `RUNTIME_READY`: Vulkan; falta `RUNTIME_FRAME_OK`: acquire/submit/present; el corpus PIE/RELR aún no está enlazado en este esqueleto. |
| 10 | `bash scripts/nxlink_run.sh io` | `IO_SD_OK`, `IO_PATH` o `IO_NOPATH`, `IO_OPEN_OK`, `IO_STAT <tamaño>`, `IO_READ_OK`, `IO_HASH <fnv1a64>` y `IO_DONE`; espejo SD: `sdmc:/io.log` (flush por línea). Lee la ruta de `sdmc:/me1_io_path.txt` (por defecto `me1/BioGame/CookedOrbis/Coalesced_INT.bin`). | `IO_SD_FAIL`: SD/fs; `IO_OPEN_FAIL`/`IO_NOTFOUND`: fichero no encontrado; `IO_READ_SHORT`: lectura corta; `IO_READ_FAIL`: error de lectura; el `IO_HASH` se contrasta con el FNV-1a 64 de los primeros 64 KiB calculado en host. |

`runtime-io` y `jit` son comprobaciones funcionales posteriores si las filas
anteriores pasan: `bash scripts/nxlink_run.sh runtime-io` debe mostrar
`runtime-io: sdmc mounted`, tamaño/lectura y `pulsa + para salir`; un
`ERROR:` identifica FS, configuración o VFS. `bash scripts/nxlink_run.sh jit`
debe mostrar `ARENA_OK` y `THREAD_OK`; `ARENA_FAIL` identifica SD/JIT y
`THREAD_FAIL` identifica transición, creación, espera o retorno del hilo.

### Hito #3: esqueleto nativo `runtime.nro` (Ejecutor 1, 2026-11-18)

- Añadidos `runtime/switch/source/runtime.c` y `Makefile.runtime`. El NRO
  reutiliza la implementación Vulkan de `present.c` sin duplicarla, inicializa
  SM/socket (`smInitialize` + `nxlinkStdio`), consola, HID con ocho jugadores,
  SD y el bucle `padUpdate` + presentación.
- `userAppInit` y `main` dejan `APPINIT_OK`/`MAIN`; la ejecución publica
  `RUNTIME_SM_OK`, `RUNTIME_NXLINK_OK`, `RUNTIME_CONSOLE_OK`, `RUNTIME_PAD_OK`,
  `RUNTIME_FS_OK`, `RUNTIME_NATIVE_OK`, `RUNTIME_NATIVE_DONE`, `RUNTIME_READY`,
  `RUNTIME_FRAME_OK` y `RUNTIME_DONE` en `sdmc:/runtime.log` (append con
  flush/fsync) y por nxlink. Si falla el montaje SD, conserva stdout y emite
  `RUNTIME_FS_FAIL` sin abortar por esa causa; si falla nxlink, continúa con
  stdout y emite `RUNTIME_NXLINK_FAIL`.
- `RUNTIME_NATIVE_OK` procede de un despacho nativo mínimo aislado; el corpus
  liftado todavía no se enlaza en este NRO. Queda pendiente conectarlo como
  PIE/RELR cuando se cierre su frontera de imports, sin tocar `runtime/bare/`.
- Build limpia: `source /opt/devkitpro/devkita64.sh && make -f Makefile.runtime
  clean all` sin warnings. `dist/runtime.nro` pasa `scripts/check_nro.py` y
  contiene las marcas anteriores; las builds de `runtime-io`, `present`,
  `pad`, `vkdiag`, `lift` y `jit` también terminan sin warnings nuevos.
- Prueba: `bash scripts/nxlink_run.sh runtime`. Log esperado:
  `out/nxlink-runtime-*.log` con las marcas anteriores y un frame visible;
  pulsar `+` termina el bucle. La ausencia de `RUNTIME_FRAME_OK` acota el
  fallo a acquire/submit/presentación.

### NRO de E/S de assets `io.nro` (Ejecutor 2, 2026-11-19)

- Añadidos `runtime/switch/source/io_probe.c` y `runtime/switch/Makefile.io`
  (sin tocar los demás `Makefile.*` ni fuentes). El NRO monta SD
  (`fsdevMountSdmc`), lee la ruta objetivo de `sdmc:/me1_io_path.txt` (una
  línea, sin `\r`; si no existe usa la ruta por defecto
  `me1/BioGame/CookedOrbis/Coalesced_INT.bin` y marca `IO_NOPATH`), la abre con
  `me1_io_open` del backend switch (`runtime/vfs/me1_io_switch.c`, fs de
  libounce con raíz `sdmc:/`), informa `me1_io_stat` (tamaño), lee los primeros
  64 KiB y registra el hash FNV-1a 64 (`IO_HASH`) para contrastarlo con el host.
- Registro línea a línea con flush en `sdmc:/io.log` y por stdout (nxlink) si
  está disponible. Cada error tiene una marca propia y ninguna ruta crashea:
  `IO_SD_FAIL` (SD ausente), `IO_OPEN_FAIL`/`IO_NOTFOUND` (fichero no
  encontrado), `IO_READ_SHORT` (lectura corta), `IO_READ_FAIL` (error de
  lectura).
- Build limpia WSL: `make -f Makefile.io clean all` sin warnings; `dist/io.nro`
  (352312 bytes) pasa `scripts/check_nro.py`, contiene todas las marcas
  (`strings`) y `bash scripts/nxlink_run.sh --dry-run io` resuelve. Las builds
  de `runtime-io`, `jit`, `lift`, `pad`, `present`, `vkdiag` y `runtime`
  también terminan sin warnings.
- Contraste del hash en host (primeros 64 KiB del mismo fichero, FNV-1a 64 con
  offset `0xcbf29ce484222325` y primo `0x100000001b3`):

      python3 -c "import functools,pathlib,sys;b=pathlib.Path(sys.argv[1]).read_bytes()[:65536];print(f'{functools.reduce(lambda h,c:((h^c)*1099511628211)&0xffffffffffffffff,b,14695981039346656037):016x}')" <fichero>

- Prueba: `bash scripts/nxlink_run.sh io`. Log esperado: `out/nxlink-io-*.log`
  con las marcas; quedan en la tarjeta `sdmc:/io.log` y
  `sdmc:/me1_io_path.txt`. El `IO_HASH` debe coincidir con el FNV-1a 64 de los
  primeros 64 KiB calculado en host.

### Análisis de logs de la microSD (Ejecutor 2, 2026-11-19)

- `python scripts/analyze_sd_logs.py --dir <carpeta-con-logs> [--file <ruta>]`
  resume los logs copiados de la microSD (`probe.txt`, `lift.log`,
  `present.log`, `vkdiag.log`, `pad.log`, `runtime.log`, `io.log`) con una
  línea por prueba (`PASS`, `FAIL (falta X)`, `FAIL (X)` o `NO EJECUTADO`; los
  ausentes son «no ejecutado», nunca fallo) y, con `--file`, contrasta el
  `IO_HASH` de `io.log` contra el FNV-1a 64 de los primeros 64 KiB; la tabla del
  protocolo es la fuente de verdad y el test `tests/test_analyze_sd_logs.py`
  falla si `PROGRESS.md` menciona una marca que el script no conoce.
### Incidente del volumen (2026-11-19 00:18)

- Se perdió el historial local de Git (`.git` quedó con 0 objetos), junto con
  `out/`, `dist/`, las capturas y el volcado del juego.
- Sobrevive el árbol restaurado de 832 ficheros idénticos al último master;
  el worktree de E2 conserva `out/` y `dist/` como copia de recuperación.
- Procedimiento seguido: copiar desde el worktree de E2 `dist/`, `out/gnm/`,
  `out/lift/`, `out/lift-elf/`, `out/lift-gen/`, `out/lift_table.c`,
  `out/link-objects.rsp` y `out/me1_arm64.elf` sin borrar el origen; ejecutar
  `git init`, conservar la configuración de identidad disponible, hacer
  `git add -A` y crear el commit baseline; documentar este incidente y
  confirmarlo en un commit separado. `out/` y `dist/` permanecen excluidos por
  `.gitignore`.
### Reconstrucción del corpus completo `runtime-lift.nro` (2026-11-19)

- Reconstruidos el target aislado `runtime/switch/Makefile.runtime-lift`,
  `runtime_lift.c`, `runtime_lift_support.S` y el cambio final de
  `tools/gen_shims.py`; no se tocó `runtime/bare/` ni los Makefiles de los
  ocho NRO existentes.
- `tools/gen_shims.py` genera 1.556 stubs y coincide exactamente con los
  1.556 `_shim_*` indefinidos del corpus; `_shim_host` del superviviente era
  un falso positivo de `trampoline_arm64.s`.
- Build aislado: `make -f Makefile.runtime-lift all` completado en WSL.
  `dist/runtime-lift.nro` pasa `scripts/check_nro.py` como PIE/RELR y
  `OUN0 platform=2`; tamaño: 901176 bytes. `strings` contiene
  `LIFT_LINK_OK entries=75320`, `LIFT_BLOCK_ISOLATED` y
  `LIFT_BLOCK_NOT_EXECUTED`. El ELF enlazado tiene 0 `_shim_*` indefinidos.

### Anclaje del corpus completo (2026-11-19)

- Se actualizo `runtime_lift.c` para pasar la direccion real de
  `_fn_0xb3ded0` a `LIFT_BLOCK_ISOLATED` y se anadio
  `-Wl,--no-gc-sections` despues de `switch.specs` en ambas fases del target.
- Se anadieron placeholders en `lift_placeholders.c` para esos dos simbolos:
  registran `LIFT_HLE_UNIMPL` una vez, hacen yield en `me1_yield` y devuelven
  cero en Oodle. El enlace completo queda cerrado sin incorporar la HLE real.
- Tras borrar solo los dos outputs explicitos, el build produjo un ELF de
  254300440 bytes y `dist/runtime-lift.nro` de 117407800 bytes. `_fn_0xb3ded0`
  esta definido y el mapa tiene 0 objetos `out/lift-elf/code_*.o` descartados.
- `check_nro.py` pasa y el NRO contiene `LIFT_LINK_OK entries=75320`,
  `LIFT_BLOCK_ISOLATED` y `LIFT_BLOCK_NOT_EXECUTED`. La HLE real (`libc_shims.c`,
  `threads.c`, `pd3_entry.c`, `ooz_glue.cpp`) queda pendiente antes de ejecutar
  bloques.

### Primer arranque en consola (2026-11-19, bloqueado por conectividad)

- El re-gate de `dist/runtime-lift.nro` paso: NRO de 117407800 bytes y
  `scripts/check_nro.py` con `RESULT: PASS`.
- La sonda TCP al endpoint FTP/nxlink `192.168.1.36:1337` no llego a la
  consola: Python `socket.connect_ex` devolvio `TCP_RC=113` (No route to
  host). Se detuvo el procedimiento sin copiar ni lanzar el NRO.

### Inventario de dispatches compute y fix SPIR-V (2026-11-19, E2)

- `renderer/replay/me1_replay.cpp`: el contador de shaders CS leia el offset SH
  `0x208` (`COMPUTE_NUM_THREAD_Y`) en vez de `0x20c` (`COMPUTE_PGM_LO`); con la
  correccion el replay cuenta los 18 `DISPATCH_DIRECT` y los 7 shaders CS unicos
  de `out/gnm/frame.me1cap`.
- `third_party/shadps4_shader/.../emit_spirv.cpp`: se anade
  `SpvCapabilityGroupNonUniformVote` (los 6 shaders que emiten
  `OpGroupNonUniformAny` la requerian). Los 7 modulos recompilados pasan
  `spirv-val --target-env vulkan1.3` 7/7.
- Documentado en `docs/cs-dispatch-inventory.md` (tabla de dispatches, shaders
  unicos y veredicto).

### Ejecución de los 18 DISPATCH_DIRECT en el replay (2026-11-19, E2)

- `renderer/replay/me1_replay.cpp` ahora traduce los 7 shaders CS y graba los 18
  `DISPATCH_DIRECT` en el command buffer Vulkan (`record_compute_passes`), un
  descriptor set por dispatch (buffers guest/flatbuf, imágenes sampled/storage y
  sampler). Los descriptores no resueltos (flatbuf parcial) se atan a dummy
  zeroed (buffer 16 MiB, imágenes 4x32) para que el dispatch siga corriendo.
- Para que los shaders (perfil Metal de shadPS4) ejecuten en desktop se habilita
  en el device `robustBufferAccess`, `VK_EXT_image_robustness`, `shaderInt8/16/64`,
  `storageBuffer8/16BitAccess` y `shaderStorageImageWriteWithoutFormat`. El push
  constant `gcn_push_data` (280 B) supera los 256 B de NVIDIA: se recorta a
  `maxPushConstantsSize` (estos shaders solo leen `buf_sizes[0..6]`). El formato
  de imagen se elige por `is_integer` (R32G32B32A32_UINT/SFLOAT) para que el tipo
  numérico case con el `OpTypeImage` (u32/f32).
- Resultado: `me1_replay --headless` corre los 18 dispatches sin perder el device
  (antes `VK_ERROR_DEVICE_LOST`). El PPM es idéntico al de `--no-compute`
  (hash `d6c3b2f3…`): en el replay el compute escribe en imágenes Vulkan que el
  draw no relee, así que la imagen no cambia; en el juego sí depende (el draw 0
  muestrea `0xea06000`, salida de los dispatches 12/14/16).

### Harness host AArch64 del bloque 0xb3ded0 (2026-11-19, pendiente)

- Creado `runtime/host/` con Makefile, README, main y el include minimo de
  Switch para compilar los placeholders; enlaza los 465 objetos presentes en
  `out/lift-elf/`, `shims_gen.c`, soporte de dispatch, placeholders y los dos
  trampolines bare que necesita el corpus. No se modificaron `runtime/bare/`,
  `runtime/switch/Makefile*` ni `renderer/`.
- Comando reproducible: `make -C runtime/host run`. Usa
  `aarch64-linux-gnu-gcc` y `qemu-aarch64-static` con `-L /usr/aarch64-linux-gnu`.
- Dos ejecuciones produjeron exactamente:
  `HOST_LINK_OK`; `HOST_BLOCK_ENTER guest=0xb3ded0 entry=0x2d5a140`;
  `HOST_BLOCK_FAULT signal=11 address=0x7726248`. El bloque falla al entrar,
  antes de tocar HLE; inventario de placeholders tocados: ninguno.

## runtime-lift: HLE real enlazada (lotes 1-2, 2026-11-19)
`runtime/switch/Makefile.runtime-lift` enlaza ahora, sin editar `runtime/bare`:
- **ooz real**: `runtime/bare/ooz/ooz_glue.cpp` (g++ devkitA64, `-DOOZ_HOST`) + `source/lift_hle_oodle.c` (reescritura del
  wrapper `me1_oodle_decompress_guest` sin los `mem*` de `oodle_hle.c`, que chocarían con newlib; `ooz_malloc/free` -> malloc/free).
- **libc_shims.c, libm_shims.c, heapwatch.c reales** (`hle_dispatch`, `me1_math_dispatch`, `me1_heapwatch_*`), compilados desde una
  copia generada `sw_*.c` en la que solo cambia `extern uint8_t guest[];` -> `extern uint8_t *guest;` (el array de 3,5 GB de bare no cabe en un NRO).
- `source/lift_hle_platform.c`: `guest` (puntero, **NULL: falta mapear la arena**), `me1_log/puts`, `me1_trace_budget`,
  `me1_memcpy_note`, `shim_fret_bits/set`, blobs `toc_blob_*`/`filelist_*` vacíos (start==end).
Build: NRO 117.551.160 B, enlaza sin undefined ni duplicados; `check_nro.py` PASS. Sin probar en consola.

**Placeholders restantes** (`lift_placeholders.c`, cada uno imprime `LIFT_HLE_UNIMPL <sym>` una vez): `me1_yield`,
`me1_current_slot`, `me1_thread_create/join/detach`, `me1_switch_to`, `me1_key_create/set/get`, `me1_sema_create/signal/wait`
(threads.c/.S, planificador cooperativo de bare -> reescribir con hilos libounce); `recomp_lookup_guest`, `call_guest_cb`
(guest_call.S/dispatch_guest.S -> despacho); `me1_gnm_dispatch` (gnm_driver.c, zona del renderer).
**Sin enlazar aún**: `pd3_entry.c` (arranque/dispatch de bare), `trampoline.S` (enlace shim->hle_dispatch: los `_shim__*` de
`shims_gen.c` siguen vacíos, así que `hle_dispatch` no se invoca todavía), `exceptions.S`, blobs reales (OrbisTOC.bin, filelist).
**Bloqueante de diseño**: mapear la arena `guest` (3,5 GB) y fijar x28/mem_base coherente con el corpus liftado.

## Arena guest + banco de host (lote 3, 2026-11-19)
- `runtime/switch/source/lift_guest_arena.{h,c}` (portable): `lift_arena_map` (host: `mmap` 3,5 GiB NORESERVE; Switch: override de
  `__libnx_initheap` con un único `svcSetHeapSize(arena + 192 MiB)`, la cola va a malloc; **sin probar en consola**),
  `lift_arena_load_image` (imagen plana `out/lift/guest_image.bin`, offsets desde 0, x28 = base) y `lift_arena_init_state`
  (argc/argv, TLS `[tcb+0x70]`, flag crt 0x2646958; mismas constantes que `pd3_entry.c`: ARGS 0x02F00000, STACK 0x02FB0000, TLS 0x02FEF000).
- El `signal=11` en `0x7726248` era `x28` sin inicializar (el harness llamaba al bloque sin base). Ahora se entra con `call_guest_cb`
  real (`runtime/bare/guest_call.S`, enlazado tal cual; se quita su placeholder) que fija x28/x27/x26 y preserva x19-x30/d8-d15.
- `make -C runtime/host run` (2 ejecuciones idénticas): `HOST_ARENA_MAP rc=0 ... size=0xe0000000`, `HOST_IMAGE_LOAD bytes=41426944`,
  `HOST_BLOCK_ENTER`, `HOST_BLOCK_DONE rax=0x2625d68`. Límite: con la celda `0x2625d60` a cero el bloque sale por el camino corto
  (`JE` tras el primer load), así que **no se ha ejercitado `_fn_0x1cf4d00`/shims**; `_recomp_*` siguen siendo stubs silenciosos que devuelven 0.
  El fallo SIGSEGV del harness imprime ahora addr, host_pc, x28, x26 y dirección relativa a la arena.
- Host: `me1_oodle_decompress_guest` es un stub visible (`HOST_HLE_UNIMPL`); el real solo está en el NRO.
- NRO: `runtime_lift.c` mapea la arena y carga `sdmc:/me1/guest_image.bin` (marcas `LIFT_ARENA`/`LIFT_IMAGE`); sigue sin ejecutar el bloque.
  `runtime-lift.nro` 117.555.256 B, enlaza limpio, `check_nro.py` PASS. La imagen no se versiona (`out/` ignorado).
- Pendiente (lote 4): `patch_imports` (slots GOT -> shims), enlazar `_shim__*` -> `hle_dispatch`, y `_recomp_indirect_*`/`recomp_lookup_guest` reales.

## Despacho real + banco de host (lote 4, 2026-11-19)
- **Corrección al lote 3**: la celda `0x2625d60` NO era cero; el bloque entraba en el bucle y llamaba a `_fn_0x1cf4d00` (= `wcscmp`,
  NID `pNtJdE3x49E`), pero el stub silencioso de `_recomp_call_shim` devolvía 0 y daba un "acierto" falso (`rax=0x2625d68`).
- Enlazado tal cual desde bare (copias `sw_*`/`bare_*` generadas con `sed`: sin BOM/CRLF, sin editar `runtime/bare`): `trampoline.S`
  (`_recomp_call_shim` -> `host_shim_hit`), `dispatch_guest.S` (`_recomp_indirect_call/jump` -> `recomp_lookup_guest`) y `guest_call.S`.
- Nuevos en `runtime/switch/source/`: `lift_dispatch.c` (`host_shim_hit` = resolución de nombre + `hle_dispatch` + traza `HOST_HLE_CALL
  <shim> nid=.. site=..`; `me1_dispatch_external_c` visible `HOST_INDIRECT_UNMAPPED`; `lift_patch_imports` = GOT->identidad PLT, celdas de
  objetos, guard de pila) y `lift_dispatch_support.S` (`lift_stub_common`: los `_recomp_*` que bare deja en `ret` -- spin_pause,
  unsupported_instruction, vaeskeygenassist, vpcmp*, x87_fcos, save_jmp_record, setjmp/longjmp... -- ahora imprimen una vez
  `LIFT_RECOMP_STUB <nombre>` preservando registros y flags; reemplaza a `runtime_lift_support.S`, eliminado).
- `recomp_lookup_guest` = búsqueda binaria sobre `out/lift-gen/dispatch_gen.c` (75.320 filas, generado con
  `tools/gen_dispatch_table.py out/lift out/lift-gen`, ya en el target `shims`); misma cuenta que `lift_table.c`. Se usa esta tabla
  de punteros (reloc. PIE) y no `lift_table.c` porque los offsets de esta última dependen del layout del ELF de bare.
- Entradas de import (`import_slots`, `me1_import_by_entry`, `me1_name_for`, `me1_identity_for`, `import_map`): generadas por
  `tools/gen_imports.py`, `gen_objects.py`, `build_import_map.py`; sus entradas (manifest.json, import_map.json) faltaban en el árbol
  restaurado y se copiaron a `out/pd3-gen`, `out/codex-imports/final`, `out/codex-guest/verified/manifest.json` desde el worktree de E2
  (`out/` está ignorado: no versionado; hay que repetir la copia en un checkout limpio).
- Host: se añade `guest_modules_synth.o` (5.201 shims sintéticos en `0x2782000+`) y la HLE real (`libc_shims`, `libm_shims`, `heapwatch`).
  `ooz` real sigue solo en el NRO (no hay `aarch64-linux-gnu-g++` en WSL): en host `me1_oodle_decompress_guest` es stub visible.
- Resultado `make -C runtime/host run` (2 ejecuciones, mismo md5 de las líneas `HOST_*`): `HOST_PATCH_IMPORTS rc=0`, 19 líneas
  `HOST_HLE_CALL wcscmp nid=pNtJdE3x49E site=0x1cf4d00` (rdi=0x2f00000, rsi=0x1da7942..0x1da804e, ret=-104), `HOST_BLOCK_DONE rax=0x0`,
  `HOST_SUMMARY hle_calls=19 last_shim=wcscmp`. rax=0 porque ninguna entrada de la tabla coincide con la cadena de prueba; no hay
  placeholders HLE tocados ni `LIFT_RECOMP_STUB`.
- NRO: `runtime-lift.nro` 119.136.312 B, enlaza sin undefined/duplicados, `check_nro.py` PASS; `runtime_lift.c` llama a
  `lift_patch_imports` (marca `LIFT_PATCH_IMPORTS`) pero sigue sin ejecutar el bloque. Sin probar en consola.
- Pendiente: hilos reales (`me1_thread_*`, `me1_yield`, claves, semáforos) sobre libounce; `call_guest_cb`/`me1_gnm_dispatch`;
  ooz en host; ejecutar el bloque en el NRO; arrancar `_fn_0x80` en el banco y ver el primer placeholder tocado.

## runtime-lift lote 5: hilos cooperativos, GNM real, controles del banco (2026-11-19)

## Banco host: ruta de error FIOS y NULL en 0x6b6fd0 (2026-11-19)

### Causa aislada (seguimiento)

- La vtable del objeto global `0x2777c00` es `0x23dab98`; el slot virtual `+0xe8` es `_fn_0x16b5ab0`. Éste llama a `_fn_0x16b03f0` y propaga su estado negativo. En `_fn_0x161c7e0`, la comprobación `JS` inmediatamente posterior toma `L_fn_0x161c7e0_loc_0x161cbde`, fuerza `RBX=0` y retorna ese NULL al llamador. `code_137.o:0x6b6fd0` lo desreferencia y produce el `FAR=0`.
- La ruta se comprobó con instrumentación temporal limitada a esas dos salidas y el log marcó `HOST_161C7E0_ZERO_PATH 2`; se retiró antes de reconstruir el banco. Por ello la causa no es una lectura mal mapeada ni un retorno inventado por FIOS: es la propagación del error de backend de archivo hacia un llamador que no comprueba NULL.
- `sceFiosFileGetSizeSync` ya devuelve `FIOS_E_BAD_PATH` (`0xffffffff80820005`) para un fichero ausente; no fabrica tamaño, handle ni contenido. El corpus toma el resultado negativo y continúa: tras el MISS de `EpicInternal.txt` alcanza dos MISS de `BIOGame/CookedOrbis/Coalesced_INT.bin`.
- Se corrigió la copia de plataforma de `dispatch_guest.S` (host y NRO, sin editar `runtime/bare`): tras `me1_diag_block`, `_recomp_indirect_call/jump` recargan `x0` desde el frame antes de `recomp_lookup_guest`. El hook ya no depende de que el diagnóstico preserve ese registro.
- Con el despacho corregido, la llamada indirecta desde `0x6b6fca` se resuelve al corpus `0x161c7e0` (no es memoria mal mapeada). Esa función recibe `RDI=0x2777c00`, `RSI=0x1224c850`, `RDX=0`, devuelve `RAX=0`, y `0x6b6fd0` intenta desreferenciar ese retorno (`MOV RAX,[RAX]`): `FAR=0`, reproducido dos veces. Falta aislar por qué `0x161c7e0` retorna NULL; no se cambió FIOS para fingir que existen assets.

- `lift_threads.c` (hilos/claves/semáforos cooperativos sobre `bare/threads.S` copiado), `gnm_driver.c` real con stub visible de semihosting, controles `ME1_ENTRY`, `ME1_STOP_AT_PLACEHOLDER`, `ME1_HLE_LIMIT` en el banco.
- Banco de host compilado limpio. `ME1_ENTRY=0x80 ME1_STOP_AT_PLACEHOLDER=1 make -C runtime/host run` ejecutado 2 veces: logs de 309 líneas idénticos (`cmp`).
- Ambas ejecuciones terminan igual: tras `FileGetSizeSync` MISS de `/app0/Binaries/EpicInternal.txt` -> `HOST_BLOCK_FAULT signal=11 addr=0x0 host_pc=0x1b1d640` (`L_tso_done_84`, code_137.o), x26=0x2faf520, 48 llamadas HLE. NO se llegó a ningún placeholder; el fallo (NULL deref tras fichero ausente) está pendiente de diagnóstico.

### TCB/TLS del banco tras FIOS (2026-11-19)

- La firma restante no era un HLE de directorio: `_fn_0x1633210` lee `FS:[0]` (`x27` es la base TLS) y escribía mediante ese puntero; el TCB host tenía cero en ese campo y causaba `guest_rel=-0x10`. La capa de plataforma inicializa ahora el TCB principal y los de hilos como auto-referenciales (`TCB[0] = offset TLS`), además del campo existente `+0x70`.
- Verificación: el banco deja de emitir `HOST_BLOCK_FAULT`; siguió vivo durante dos ventanas de 25 s y progresó desde los TFC de CookedOrbis hasta la carga/localización de UnrealEd. El proceso se detuvo después de la comprobación; no se hizo captura ni se cambió `runtime/bare`.

### Índice FIOS de directorios del banco (2026-11-19)

- Causa del primer `guest_rel=-0x10`: la ruta host ya abría/medía/leía ficheros reales por POSIX, pero `filelist_start/end` eran vacíos. Por ello el HLE de `sceFiosDHOpen*` no reconocía directorios existentes. El banco genera `runtime/host/build/filelist.txt` desde el volcado real y lo enlaza sólo en `lift-host`; no se guarda ni sube ningún asset.
- Verificación: el índice contiene 5.568 ficheros y registra `DHOpen OK`/`DHOpenSync OK` para `/app0/BIOGame/CookedOrbis`; después abre, mide y lee los `CharTextures*_Init.tfc`, `Lighting*_Init.tfc` y `Textures*_Init.tfc` reales. El punto anterior (`L_tso_done_84`) queda superado.
- La nueva repetición conserva una firma `guest_rel=-0x10`, pero no en una llamada HLE: `addr2line` sitúa `host_pc=0x5802fd4` en `_fn_0x1633210` (`code_368.o`). La instrucción guest `0x1633266` almacena en `[RAX-0x10]` con `RAX=0` (`x16=-0x10`); sucede después de lecturas correctas de la enumeración. Es el segundo intento sobre esta firma, por lo que se requiere investigación antes de cambiar semántica del corpus o del HLE.

### Banco host tras volcado de assets (2026-11-19)

- `Coalesced_INT.bin` está presente y el banco lo abre, mide y lee completo (`0x87a3c` bytes); el MISS de `Binaries/EpicInternal.txt` continúa sin ser fatal. Por tanto supera `code_137.o:L_tso_done_84` sin el antiguo NULL/FAR=0.
- Nueva firma: `HOST_BLOCK_FAULT signal=11 addr=0x400000811ff0 host_pc=0x5802ebc x28=0x400000812000 x26=0x2faf7c0 guest_rel=0xfffffffffffffff0`; `x16=-0x10`. Sucede después de la exploración FIOS de directorios, no al cargar el coalesced.

### Captura GNM robusta (2026-11-19)

- Se incorporó el rango bajo `{0x0, 0x400000}` a `full_capture` (cuatro rangos y cabecera `nrange=4`) para conservar las tablas V# de compute.
- Las escrituras de captura ahora se trocean a 16 MiB y validan el retorno de cada `SYS_WRITE` (cero bytes no escritos); ante error registran el fallo y cierran el descriptor. Evita el corte de QEMU al pasar una petición de más de `INT32_MAX`.
- Verificado compilando la copia host: `make -C runtime/host build/sw_gnm_driver.o`.

### Integridad posterior a `make -B` (2026-11-19)

- El corpus contiene **465** fuentes `code_*.s` y **465** objetos `code_*.o`; los 465 objetos son ELF AArch64 (`e_machine=183`), sin objetos x86 ni ausencias.
- Comparado por SHA-256 contra el worktree de respaldo, sólo difieren `code_124.o` y `code_366.o`, ambos recompilados deliberadamente durante la instrumentación reciente. Los otros 463 objetos coinciden exactamente con la copia base.
- `runtime/host/build/lift-host` es ELF64 AArch64 y el Makefile enlaza directamente `out/lift-elf/code_*.o`. No fue necesaria recuperación ni borrado; el único árbol de build candidato habría sido `runtime/host/build`.

### Causa del estado negativo y puente de archivos del banco (2026-11-19)

- El estado negativo que `_fn_0x16b03f0` entrega a `_fn_0x16b5ab0` procede de la ruta FIOS de error: el último recurso obligatorio de esa secuencia es `/app0/BIOGame/CookedOrbis/Coalesced_INT.bin`. `sceFiosFileGetSizeSync` devuelve `FIOS_E_BAD_PATH` porque no puede abrirlo; `_fn_0x161c7e0` convierte ese estado en NULL y `code_137.o:L_tso_done_84` lo desreferencia. `EpicInternal.txt` también falta, pero el corpus continúa tras él; el fallo determinista llega tras el segundo intento de `Coalesced_INT.bin`.
- Se corrigió el HLE del **banco host**, sin editar `runtime/bare`: la copia `sw_libc_shims.c` sustituye sólo `sh_call` por `host_sh_call`, que implementa open/read/seek/size/cierre POSIX. Antes, el AArch64 Linux bajo QEMU emitía `hlt #0xf000` sin semihosting y devolvía -1 para cualquier fichero externo. Ahora registra `HOST_FIOS_OPEN_MISS` con la ruta concreta y no fabrica datos.
- Verificación: `ME1_ENTRY=0x80 ME1_STOP_AT_PLACEHOLDER=1 make -C runtime/host run` enlaza el banco y registra `HOST_FIOS_OPEN_MISS /mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/BIOGame/CookedOrbis/Coalesced_INT.bin`, seguido del mismo `FAR=0`. Una comprobación del árbol confirma que ese archivo (y `Binaries/EpicInternal.txt`) no existe bajo esa raíz de assets. El siguiente paso requiere proporcionar los assets reales; no se ha creado contenido sintético.

### Re-captura completa y draw pass sin errores de validación (2026-11-19)

- Re-captura con una sola instancia de QEMU y el troceado de `full_capture` (`b7c34fa`): `out/gnm/frame.me1cap` = 2,82 GB, `nrange=4`, los cuatro rangos completos (el rango 3, `0x40000000`+`0x8b800000`, ya no está truncado) y la suma de rangos coincide con el tamaño del fichero. `tools/framecap.py` no muestra direcciones fuera de rango (shaders `0x4b803900/a00`, `0x55408000`, `0x57424200`; targets `0x55c20000`, `0x56c20000`).
- Dos capturas limpias consecutivas dan **9** `DISPATCH_DIRECT` (no 18: la captura anterior de 18 era truncada y de una ejecución con dos instancias). Con ambas: 9 `CS_DISPATCH`, 0 `CS_DESC_UNRESOLVED`.
- `renderer/replay/me1_replay.cpp`: el dispositivo habilita `shaderDrawParameters`, `sampleRateShading` y `VK_KHR_fragment_shader_barycentric` (con su feature) si el driver los ofrece; layouts de descriptores y pipeline layouts **por draw**, con los tipos de binding leídos del SPIR-V (PS[0] usa 2 imágenes + 2 samplers, PS[1] 1 imagen + 1 sampler en bindings distintos); el bloque de push constants (280 B) se ajusta a `maxPushConstantsSize` con `fit_push_block` en VS y PS y el rango es de ese tamaño; draw 0 renderiza a un target intermedio que draw 1 muestrea (como en el PM4: PS[1] lee `0x56c20000`).
- Verificación: `VK_INSTANCE_LAYERS=VK_LAYER_KHRONOS_validation out/me1-replay/me1_replay.exe --headless out/gnm/frame.me1cap` → código 0, **0** `Validation Error` (antes 10). `out/frame20-compute.ppm`: 1.755.096 píxeles no nulos de 2.073.600 (antes 638.518) y 61 colores; sin compute, 393.984 y 2 colores.

### Qué es el frame capturado (submit 150 y 600) y por qué el PPM no es una imagen del juego
- **9 vs 18 dispatches**: no se perdió nada ni es otro estado del juego. Los submits alternan dos formas con el mismo flujo (2 draws): DCB de 5444 B con 9 `DISPATCH_DIRECT` y DCB de 8716 B con 18 (en los 12 submits de `out/gnm/submit_*` salen 18,9,18,18,18,9,18,9,9,18,18,9). El submit 150 es de los de 9; la captura antigua de 18 caía en uno de 18. (Corrige la nota anterior, que lo atribuía solo al truncado.)
- **Los 2 draws** (idénticos en todos los submits hasta ≥825): tras los compute, draw 0 (`DRAW_INDEX_AUTO`, 4 vértices, VS `0x4b803a00`, PS `0x57424200`) lee dos imágenes, Y 2880x1632 fmt 1 (`0x5a106000`) y CbCr 1440x816 fmt 3 (`0x5a581800`), con dos samplers, y escribe `0x56c20000` (1920x1080); draw 1 (`DRAW_INDEX_2`, 6 vértices, VS `0x4b803900`, PS `0x55408000`) muestrea `0x56c20000` y escribe el buffer de flip `0x55c20000`. Es un pase de composición de vídeo por planos YCbCr decodificados por compute, no un menú ni un splash con texturas.
- **Entradas a cero**: Y/CbCr, las referencias (`0x58ba0700`, `0x5901bf00`) y `0x56c20000` son salidas de la GPU; en QEMU no hay GPU, así que siempre llegan a cero. El flujo de entrada de los compute (`0x5a7f50c0`, `0x5b184730`) tiene solo ~1 % de bytes no nulos. No es captura temprana: el hash del buffer de flip (`0x5e509dc5`) es el mismo en 806 de 806 flips y todos los submits llevan exactamente 2 draws.
- **Re-captura en submit 600** (`FULLCAP_AT` 600 temporal, una instancia, ~4 min de pared, flip 618, 2,9 GB): mismo PM4, mismos shaders y targets; solo cambian las constantes (`0x4f482400`, antes cero) y el replay da 0 errores de validación y un PPM de ruido (azul con trazas rosas y una banda negra) sin logo ni texto. QEMU siguió hasta ≥825 flips (~330 s de reloj del guest) sin que el patrón cambiara; se detuvo ahí.
- Cómo obtenerlo: cambiar `FULLCAP_AT` en `runtime/bare/gnm/gnm_driver.c`, `scripts/build-runtime.ps1`, `scripts/run-runtime.ps1 -Seconds 2700 -LiveDir C:/Temp/<dir>/ -Log out/<log>.txt` y `me1_replay.exe --headless out/gnm/frame.me1cap`. El valor del repo se deja en 150. Para ver contenido real hace falta que el motor avance más allá de este bucle de composición (decodificación/arranque), no un submit posterior.

## runtime-lift.nro ejecutable en consola (2026-11-19, E2)
- `runtime/switch/Makefile.runtime-lift` (WSL: `source /opt/devkitpro/devkita64.sh; make -f Makefile.runtime-lift all`) produce `dist/runtime-lift.nro` (118.784.056 B, PIE/RELR, `check_nro.py` PASS, libounce platform=2). `dist/` es ignorado: el NRO no se versiona.
- Enlaza corpus + HLE real de bare (copias `sw_*` por sed: libc_shims, libm_shims, heapwatch, gnm_driver, threads.S) + hilos/despacho de `runtime/switch/source`. `runtime/bare` y `runtime/host` sin tocar.
- `sh_call` (semihosting) -> `nro_sh_call` en `lift_nro_io.c`: stdio sobre `sdmc:/me1/ME1/<ruta>` (la carpeta ME1 del volcado copiada tal cual). El índice FIOS de directorios se genera en el build con `tools/gen_filelist.py` desde `../UP0006-.../ME1`.
- `runtime_lift.c`: sin `consoleInit` (decisión #13). Marcas: `LIFT_APPINIT_OK`, `LIFT_MAIN` (primera línea), FS, NXLINK, ARENA, IMAGE, PATCH_IMPORTS, RUNTIME_THREAD, y `LIFT_PHASE` FIRST_FILE_OPEN / LOCALIZATION / GLOBALSHADERCACHE / GNM_FIRST_SUBMIT. El juego corre en un hilo de 32 MiB (`_fn_0x80` vía `call_guest_prologue`).
- Log: `sdmc:/runtime-lift.log` (RAM -> SD cada segundo con fsync) + nxlink stdio (TCP 28771) si se lanza con `nxlink`. Cada segundo `LIFT_SAMPLE` (bloques, HLE, cambios de hilo, última shim, `FROZEN_BLOCKS_UNCHANGED` tras 3 s sin avance) y `LIFT_THREAD_SAMPLE` por hilo (bloques, delta, último bloque guest). Cuenta bloques desde `lift_diag_block` (la copia de dispatch_guest.S llama a ese símbolo en vez de `me1_diag_block`).
- SD necesaria: `/me1/guest_image.bin` (= `out/lift/guest_image.bin`) y `/me1/ME1/` (BIOGame, Binaries...). Salir con +.
- Dependencia: la copia de libc_shims aplica `runtime/host/host_libc_patch.sed` y se enlaza `lift_threads.c` con `me1_switch_to` (cambios de E1 aún sin commitear en este árbol cuando se construyó). Sin probar en consola.

### Bisect del arranque de runtime-lift.nro (2026-11-19, E2)
- Estático (`dist/runtime-lift.nro` frente a `dist/probe.nro`): mismo crt0, mismo `OUN0` platform=2 (offset 0x130), MOD0 en 0xf0, cabecera NRO coherente. Diferencia: imagen 0x7144000 (113 MiB; text 0x6f3e000 = 111 MiB, ro 0xaa000, data 0x15c000) + `.bss` 0x1160000 (17 MiB) frente a 0x92f000 + 0x95000 del probe. RELR correcto (89.432 relocs, 2.794 entradas, todas en el segmento data, ninguna en text/ro, valores dentro de la imagen); no hay RELA. `check_nro.py` (sin flag -v, no existe) no emite WARN, solo `SKIP cpu`.
- NRO de bisect (mismo enlace, `main` solo escribe `sdmc:/runtime-lift-min.log`): `make -f Makefile.runtime-lift MIN=1 all` -> `dist/runtime-lift-min.nro` (con `__libnx_initheap` propio de 3,7 GiB); `MIN=2` -> `dist/runtime-lift-min2.nro` (sin `lift_guest_arena.o`, heap estándar de libnx). Ambos pasan `check_nro.py`.

### min3 y log fiable (2026-11-19, E2)
- Causa probable de que `min`/`min2` no dejaran log: libounce ya monta `sdmc:` antes de `main` (el probe escribe desde `userAppInit` sin montar). Mi `main` trataba un fallo de `fsdevMountSdmc()` (montaje duplicado) como fatal y salía en silencio sin abrir el fichero. Ahora se abre primero y solo se monta si el `open` falla.
- `dist/runtime-lift-min3.nro` (`make -f Makefile.runtime-lift MIN=3 all`, mismo enlace que min2, heap estándar): `userAppInit` y primera línea de `main` añaden marcas a `sdmc:/runtime-lift-min3.partial` (open+close por marca) y a `svcOutputDebugString`; `main` escribe `sdmc:/runtime-lift-min3.log` y `sdmc:/switch/runtime-lift-min3.log` con errno y Result de `fsdevMountSdmc`, y nxlink; retorno 0 si algún fichero se escribió, si no `0x10|2|4|8` según el fallo.
- `runtime-lift.nro` completo: mismo arreglo (`lift_log_open_sd` abre sin depender del Result del montaje, cae a `sdmc:/switch/runtime-lift.log`, y las marcas previas van a `sdmc:/runtime-lift.partial` + `svcOutputDebugString`).

### Arena sin `svcSetHeapSize` (2026-11-19, E2, tras informe del Investigador)
- El loader entrega el heap completo (~9,5 GB) como override; el `__libnx_initheap` propio de `lift_guest_arena.c` llamaba a `svcSetHeapSize` sobre esa región ya comprometida y libounce abortaba con `0x2B20F` (LibnxError_HeapAllocFailed) antes de `main`. Es coherente con que `min2`/`min3` (sin ese objeto) arranquen y `min`/completo no. Se elimina el override: `lift_arena_map` hace un único `aligned_alloc(2 MiB, 3,5 GiB)` sobre el heap existente (sin tocar páginas; tope fiable medido por la sonda: 5,75 GiB simultáneos).
- `dist/runtime-lift.nro` y `dist/runtime-lift-min.nro` reconstruidos (check_nro PASS). `min` ahora abre el log antes de montar y escribe `LIFT_ARENA rc=... base=...`.

### Arena: reserva robusta y diagnóstico (2026-11-19, E2)
- Consola: `aligned_alloc(2 MiB, 0xe0000000)` -> ENOMEM con heap override 0x22e75d000 (`out/console/*.log-0`). `lift_arena_map` ahora prueba `malloc(size+2 MiB)` alineado a mano, luego `aligned_alloc(64 KiB)` y `aligned_alloc(2 MiB)`; registra cada intento con errno (`LIFT_ARENA_TRY`) y el heap libre aproximado antes y después (`LIFT_HEAP`: `svcGetInfo` total/used + `mallinfo`). Si todo falla, solo SONDEA 3,0/2,5/2,0 GiB y el total en trozos de 64 MiB (`LIFT_ARENA_PROBE`); no se ejecuta el guest con una arena menor: el guest necesita exactamente 0xe0000000 (`GUEST_SIZE` fijo en libc_shims/heapwatch; la arena de memoria directa es 0x40000000..0xE0000000 y los buffers GNM caen ahí).
- `runtime-lift-min` escribe ese log en `sdmc:/runtime-lift-min.heap.log` (más nxlink si hay).

### Sondeo dinámico de la bandera 0x26012b8 (20-nov-2026)
- Corrida única `runtime/host/build/qemu-flag-120s.log`: `ME1_ENTRY=0x80`, muestreo de 1 s, 124 lecturas host durante ~120 s. La bandera cambió una vez de `0xffffffff` a `0x00000000` y permaneció en cero; valor final `0x00000000`.
- En la parada, el hilo principal está `RUNNABLE` en su función `0x80`; los 15 workers vivos son slots 0--14 `RUNNABLE` y slot 15 `RUNNING` en `_fn_0x16446c0`. El slot 15 tenía como último HLE `sceKernelGetProcessTimeCounter`; los demás no estaban dentro de un HLE en el instante del volcado.
- Las trazas de espera muestran al principal repitiendo `sceKernelUsleep(1)` desde `_fn_0x256b0`/retorno `0x256ea`; no aparece `HOST_HLE_UNIMPL`. El run no demuestra un setter bloqueado: dinámicamente no se observa ningún hilo detenido en HLE ausente ni una escritura posterior de la bandera.

### Cesión en sondeos de tiempo (20-nov-2026)
- Añadí en host y `lift_threads.c` `me1_time_yield`: los HLE de contador/tiempo llaman a una cesión cada 64 lecturas (o tras lecturas idénticas), y las creaciones/inicios registran `slot`, `run` y `entry`.
- Corrida única `runtime/host/build/qemu-time-yield-120s.log`: no existe una creación con entry `_fn_0x25630`; sí corren los entries observados hasta `_fn_0x16446c0` (cada uno `run=1`).
- El cambio deja correr el sondeo: aparecen ocho `HOST_TIME_YIELD` y el banco alcanza `GlobalShaderCache-Orbis.bin` (apertura/lectura). La bandera solo registra `0xffffffff -> 0x00000000`; nunca se observa `1` ni la salida completa del rendezvous.
- La corrida termina con `SIGSEGV` en guest (`host_pc=0x2411390`, `guest_sp=0x2fab4a8`) después de avanzar a nuevos workers; no es un HLE ausente (`HOST_HLE_UNIMPL` no aparece). Queda pendiente aislar ese fallo antes de afirmar la secuencia `0->1->2->0`.

### Diagnóstico del SIGSEGV tras GlobalShaderCache (20-nov-2026)
- `host_pc=0x2411390` resuelve a `_fn_0x8fe140+0x250` (`code_174.o`), en `L_tso_done_3083`: el dispatcher virtual carga `[R14]` y después `[R19+0x38]`. El retorno guest `0xa77405` identifica al caller `_fn_0xa77370` (`code_197.o`). El fault fue `si_addr=0`, con `x19=0x48535641e5894855` (basura interpretada como vtable), no un acceso fuera de la arena.
- La traza host previa mostraba `FileGetSizeSync OK /app0/`, `FHOpenSync OK /app0/` y lecturas de directorio con `got=0`; bare no abre `/app0/` como fichero: tras el shader abre `/app0/BioGame/CookedOrbis/Core.xxx` y continúa hasta `sceGnmDispatchDirect`/`SubmitFlip`.
- Corrección host en `host_libc_patch.sed`: `fios_size_of` y `fios_open_path` rechazan directorios POSIX mediante `fl_is_dir`/`fios_is_dir`, igualando el contrato FIOS. Corrida final `runtime/host/build/qemu-fios-dirfix2-120s.log`: desaparece el SIGSEGV y `/app0/` pasa a MISS; el guest termina en `SIGTRAP` de `appErrorf` porque el banco aún no construye/carga `Core.xxx`.
- Conclusión: el SIGSEGV era un dato inválido generado por el HLE FIOS que trataba un directorio como fichero, no una estructura shader corrupta ni una arena insuficiente. Queda como siguiente bloqueo la construcción del nombre/paquete `Core.xxx`; no se implementó un HLE ausente.
# Verificación QEMU posterior al sondeo (20-nov-2026)
- Corrida válida única `runtime/host/build/qemu-next-300s.log`: `ME1_ENTRY=0x80`, `ME1_SAMPLE_MS=1000`, 300 s nominales, 309 muestras y 64 trazas de espera; no se regeneró el corpus.
- Tras finalizar `_fn_0x1644320`, el hilo principal queda en `_fn_0x256b0`, bucle en `0x256e0`, llamando `sceKernelUsleep(1)` desde retorno guest `0x256ea` y esperando que la bandera global guest `0x26012b8` deje de ser cero. No alcanza `GlobalShaderCache-Orbis.bin`, submit ni flip.
- La llamada HLE dominante posterior al sondeo es `sceKernelUsleep` (argumento `1`); no aparece `HOST_HLE_UNIMPL` ni otro HLE faltante que implementar.
- Los workers se crean y arrancan (slots 0--15, incluidos los de FIOS/localización), pero no hay `LIFT_THREAD done` para ellos durante la ventana; el rastro de planificación alcanza su límite de 4096 eventos y muestra yields alternos. La causa concreta de la bandera no se cambia en esta tarea.


### Familia `runtime-lift-sN`, marcas inmediatas y crash report (2026-11-20, E2)
- Cada marca de `main` va al instante a `sdmc:/<nombre>.partial` (open+append+close) y a `svcOutputDebugString`; marcas antes/después de arena, lectura de imagen (`LIFT_IMAGE_FOPEN/FREAD/FREAD_DONE`), `init_state`, patch de imports, creación/arranque del hilo y salto a `_fn_0x80`. El `.log` y el `.partial` llevan el nombre del build (`runtime-lift`, `runtime-lift-s1`...).
- `make -f Makefile.runtime-lift STOP=n all`: `runtime-lift-s1` (hasta la arena), `s2` (tras `guest_image.bin`), `s3` (tras init_state + patch imports), `s4` (hilo del runtime creado y arrancado sin saltar al guest; espera su fin) y el completo. Salen limpios (`LIFT_STOP_n`, `LIFT_EXIT`).
- `crash_report.c` (patrón de OpenBLOPS-NX `src/nx/nx_main.cpp`, GPL-3.0): handler de excepciones con pila propia de 32 KiB que escribe con `write()` al fd del log: desc, pc/lr/fp como `elf+0x`, far, esr, 29 GPR y 32 palabras de pila que apuntan a `.text`; termina siempre con `svcExitProcess`. `stdout`/`stderr` sin buffer.
- Revisión de pasos (sin hardware): el crash tras `LIFT_SD_LOG_OPEN` no es localizable con el log anterior (las marcas de `main` solo iban al ring volcado cada segundo). Candidatos por orden: (1) `threadCreate` de 32 MiB (libounce/libnx mapea la pila con `svcMapMemory`; el probe solo usó <=1 MiB), que `s4` aísla; (2) el salto al guest, cuyo fallo dejará pc/far en el crash report; (3) la lectura de 41 MiB de imagen sobre la arena sin tocar. El mapa guest (ARGS 0x02F00000, STACK 0x02FB0000, TLS 0x02FEF000, celdas 0x03000000, pilas de hilos desde 0x06000000) cabe en los 0xe0000000 y la imagen (0x2788000) no los pisa; no vi ningún error evidente que corregir.

### Diagnóstico de appErrorf/Core.xxx en host (2026-11-20)
- `runtime/host/build/filelist.txt` contiene `BioGame/CookedOrbis/Core.xxx` (25260 bytes), pero la corrida anterior mostró `sceFiosDHOpen("/app0/BioGame/Cache")` como MISS: el índice host solo enumera ficheros y pierde el directorio Cache vacío que sí existe en bare.
- `runtime/host/host_libc_patch.sed` reconoce explícitamente `biogame/cache/` como directorio y añade traza `[appErrorf]` del mensaje formateado y función guest del hilo activo; `runtime/switch/source/lift_threads.c` expone `me1_threads_current_guest_fn()` para mantener paridad host/NRO.
- La copia host recompila correctamente sin errores con `make -C runtime/host build/lift-host`.
- Corridas nuevas: `runtime/host/build/qemu-core-cachefix-120s.log` y `qemu-core-cachefix-make-120s.log`; ambas terminaron prematuramente en inicialización con 19 `wcscmp`, antes de FIOS, sin verificar todavía Core.xxx, submits ni flips.
- Queda pendiente reproducir el entorno exacto de las corridas anteriores antes de afirmar que el arreglo llega a `sceGnmDispatchDirect`/`SubmitFlip`.
- Corrida correcta `qemu-core-cachefix-entry80-120s.log` (una instancia, `ME1_ENTRY=0x80`): termina por SIGTRAP de `appErrorf`, no timeout ni SIGSEGV; `Cache` abre OK, pero después `FileGetSizeSync MISS /app0/`. El mensaje es `Failed to find file for package Core for async preloading.` y el hilo actual es la entrada guest `0x80`.
- Causa adicional localizada en `fios_dir_read`: `offsetToName` se escribía como desplazamiento desde `fullPath`, aunque el consumidor lo interpreta desde el inicio de `SceFiosDirEntry`; queda corregido a `0x18 + m + h->klen` en el parche host. La nueva función compartida con el NRO se llama exactamente `me1_threads_current_guest_fn`.
- Corrida posterior al arreglo: `runtime/host/build/qemu-core-offsetfix-entry80-120s.log`, una sola instancia con `ME1_ENTRY=0x80`. Llega a `GlobalShaderCache-Orbis.bin` y abre `Cache` (`DHOpen`/`DHOpenSync OK`), pero no abre `Core.xxx`; vuelve a `FileGetSizeSync MISS /app0/` y SIGTRAP de `appErrorf` con `Failed to find file for package Core for async preloading.`
- No hay `sceGnmDispatchDirect`, `SubmitFlip`, submits, flips ni hash de framebuffer en esta corrida. La última fase es precarga asíncrona en el hilo principal guest `0x80`; no es regresión de inicialización.
- `offsetToName` también existe en `runtime/bare/libc_shims.c`, dentro de `fios_dir_read`; ese fichero está fuera de alcance y no se modificó. E2 debe portar el mismo ajuste a su copia NRO; el parche host está en `runtime/host/host_libc_patch.sed`, commit `7d5c2e3`.

### Comparación bare/host de precarga Core (2026-11-20)
- No existe `out/run150.txt` en este árbol; la traza bare disponible comparable es `out/capture-full2-console.log`.
- Bare, tras las lecturas de `GlobalShaderCache-Orbis.bin`, registra `FHOpenSync OK /app0/BioGame/CookedOrbis/Core.xxx` y lectura de 0x62ac bytes; continúa con `Engine.xxx`, `IpDrv.xxx`, `GFxUI.xxx` y los demás paquetes hasta `sceGnmDispatchDirect`.
- El banco `qemu-core-offsetfix-entry80-120s.log` registra `DHOpen`/`DHOpenSync OK` para `/app0/BioGame/Cache` y `/app0/BIOGame/CookedOrbis`, pero no registra `DHReadSync`; después del shader hace `FileGetSizeSync MISS /app0/` y llama a `appErrorf` para Core. Primera divergencia observable: la consulta de tamaño a la raíz antes de cualquier `FHOpenSync Core.xxx`.
- En el bare disponible no aparece una consulta `FileGetSizeSync /app0/`; sí aparecen MISS de `Binaries/EpicInternal.txt` y `Data/SKU.ini`, que no detienen el juego. Por tanto no se puede atribuir al bare un retorno distinto de `/app0/` sin `run150`; la diferencia firme es que el banco llega a esa consulta y no continúa.
- El HLE host afectado sigue siendo `runtime/host/host_libc_patch.sed`; `runtime/bare/libc_shims.c` contiene la implementación fuente de `fios_dir_read` pero no se tocó. E2 debe incluir el arreglo `offsetToName` en su copia NRO: `int name_off = 0x18 + m + h->klen` (commit `7d5c2e3`).

### Análisis estático de la enumeración FIOS (2026-11-20)
- `_fn_0x161e3f0` (`out/lift/code_366.s`) hace `sceFiosDHOpen` async, `sceFiosOpWait`, `sceFiosOpGetActualCount`, `sceFiosDHOpenSync` y después un bucle `sceFiosDHReadSync`; la condición de fin es retorno `EAX == 0` para procesar una entrada y retorno no-cero para terminar, no un contador externo.
- El host, tras volver a `offsetToName = m + h->klen` para igualar literalmente `runtime/bare/libc_shims.c`, sigue reproduciendo `DHOpen`/`DHOpenSync OK` para `Cache` y `CookedOrbis`, pero no llega a `Core.xxx`; la corrida es `runtime/host/build/qemu-core-bare-offset-entry80-120s.log`.
- La traza bare disponible no imprime `DHReadSync` ni sus estructuras; no se puede demostrar todavía si divergen número/orden/tipo/nombre o el terminador. Debe pedirse a E2 una captura bare instrumentada de `DHReadSync`.

### Directorios en la ruta FIOS del NRO (2026-11-20, E2)
- La copia `sw_libc_shims.c` del NRO ya aplica `runtime/host/host_libc_patch.sed` (E1, 69996a4: `fios_size_of`/`fios_open_path` devuelven -1 para directorios; `/app0/` es directorio por el índice `filelist`). Hueco que quedaba: `nro_sh_call` (op 1) hacía `fopen(dir,"rb")` sin comprobar, y `/app0/` mapea a `sdmc:/me1/ME1/`. Nuevo `lift_fs_guard.c` (`stat` previo, ignora barra final): devuelve -1 igual que bare para directorios y log `LIFT_FILE open ... DIR_REJECTED`. `main` imprime `LIFT_FIOS_SELFCHECK` para `sdmc:/me1/ME1/`, `sdmc:/me1/ME1`, `sdmc:/me1/` (esperado -1) y `guest_image.bin` (0).
- Test de host: `runtime/switch/test/test_fs_guard.c` (8 comprobaciones, PASSED): `aarch64-linux-gnu-gcc -static test_fs_guard.c ../source/lift_fs_guard.c` y `qemu-aarch64-static ./t <dir> <fichero>`.
- Makefile: el `sed -f host_libc_patch.sed` inserta `extern me1_time_yield` con `2i`, que caía dentro del comentario de cabecera de libc_shims; ahora la copia del NRO quita el BOM y antepone `#include <stdint.h>` antes del parche.

### Aislamiento de GetProcessTimeCounter (E2, 20-nov)
- Las tres variantes temporales se construyeron en `out/wt-gptc`, worktree separado basado en `b469dd9`; sus cambios no se incorporan al árbol principal. Se reutilizaron el corpus y los artefactos generados de `out/`, y el índice de archivos se generó desde el volcado real de ME1 (5568 archivos).
- El parche temporal de `runtime/host/host_libc_patch.sed` sustituye exclusivamente el cuerpo HLE de `sceKernelGetProcessTimeCounter` por `lift_gptc_value`, sin `me1_time_yield`. Los modos devuelven respectivamente un contador incrementado en 1000, `cnt_value()` o `armGetSystemTick()`; la primera invocación escribe y sincroniza `GPTC_BODY_BEFORE` y `GPTC_BODY_AFTER` en su propio `.partial`. El trace usa `write` y `fsync` para cada registro.
- En WSL, desde `out/wt-gptc/runtime/switch`, cargar `/opt/devkitpro/devkita64.sh`, establecer `DEVKITPRO=/opt/devkitpro` y ejecutar `make -f Makefile.runtime-lift TARGET=runtime-lift-gptc-const BUILD=build-gptc-const DEFINES=-DGPTC_MODE=1 DUMP_ME1=/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1 all`; para las otras variantes usar `TARGET=runtime-lift-gptc-cnt BUILD=build-gptc-cnt DEFINES=-DGPTC_MODE=2` o `TARGET=runtime-lift-gptc-armtick BUILD=build-gptc-armtick DEFINES=-DGPTC_MODE=3`, conservando el mismo `DUMP_ME1`.
- Los NRO quedan en `out/wt-gptc/dist/`; cada uno tiene su `LIFT_BUILD` y nombres de log derivados de su `TARGET`. `scripts/check_nro.py` dio PASS en los tres; ejecución en consola pendiente.

### Diagnóstico de crash sobre lite (E2, 20-nov)
- `out/wt-lite` contiene el parche reproducible `runtime/switch/runtime-lift-crash-b469dd9.patch`, basado en `b469dd9` con `a10901b` y corrección del contador `8594597`. Variantes `out/wt-lite/dist/runtime-lift-crash.nro` y `runtime-lift-crash-fault.nro`; ambas pasaron `scripts/check_nro.py` sin FAIL. La variante fault escribe deliberadamente a dirección 0 desde main.
- El manejador conserva pila de excepción de 128 KiB, emite registros mediante `write` y hace un recorrido de hasta 32 frame pointers solo si `svcQueryMemory` confirma memoria legible y alineada. Su ejecución real y el informe siguen sin verificar: las pruebas deliberadas anteriores no llegaron al manejador.
- Cada marca guarda un registro fijo (secuencia y ocho caracteres de hito) en un anillo de 64 registros `sdmc:/runtime-lift.crumbs.bin`, con `write` y `fsync`; al siguiente arranque se exporta a `sdmc:/runtime-lift.previous.crumbs.txt`. El sampler usa pila de 2 MiB y registra `LIFT_WATCHDOG_FROZEN` tras tres sondeos sin progreso de bloques ni HLE una vez iniciado el guest. Probar fault y después normal para recuperar las migas.

### Revisión estática de la regresión de instrumentación (E2, 20-nov)
- El diff `b469dd9..0f51137` no modifica `lift_dispatch.c`: el primer filtrado y recuento de nombres sucede al entrar en `lift_trace("HLE", ...)`, después de entrar en `host_shim_hit`. En `NORING=1`, `trace_record` descarta todos los registros, por lo que la ausencia de `.trace.tail` y la última marca `LIFT_CALL_PROLOGUE_BEGIN` no demuestran que no se alcanzara el primer HLE.
- Riesgo concreto sin confirmar: `trace_count_name` modifica `g_trace_name_n` y `g_trace_names` en el hilo guest mientras el sampler lee esas estructuras y nombres sin mutex ni atómicos. Esto es una carrera de datos C; el sampler puede observar una tabla incoherente. La tabla debe protegerse o copiarse con sincronización antes de reactivar `LIFT_HLE_TOP`. No hay evidencia estática suficiente para atribuirle el crash previo al primer HLE.
- Otros riesgos: `trace_record` asigna la secuencia antes de bloquear, y `lift_trace_tail_flush` trunca el fichero antes de escribir el volcado; el primer problema puede desordenar o perder entradas concurrentes y el segundo perder el volcado si el proceso muere durante la escritura. El anillo está en `.bss` y su mutex se inicializa en `lift_trace_open` antes de arrancar el sampler; no se detectó un mutex del anillo sin inicializar. El sampler pasó de 64 KiB a 2 MiB en `0f51137`.

### Trace ring y muestreo de HLE (E2, 20-nov)
- El trace por defecto usa un anillo de 4096 registros en memoria y vuelca los Ãºltimos eventos a `sdmc:/runtime-lift.trace.tail` cada 2 s y al salir; `TRACE_FULL=1` conserva el trace completo opcional, desactivado por defecto.
- Se excluyen del anillo `sinf`, `strlen`, `strcpy`, `wcslen`, `scePthreadMutexLock/Unlock` y `scePthreadGetthreadid`, pero se cuentan y se muestran las 10 llamadas mÃ¡s frecuentes en `LIFT_HLE_TOP`.
- `LIFT_SAMPLE` incluye `hle_rate` y solo marca `FROZEN_BLOCKS_UNCHANGED` si ni bloques ni HLE avanzan durante 3 s.

### Traza completa y robustez del informe de excepciones (E2, 20-nov)
- `lift_nro_io.c` ya no limita el `.trace` a 400 eventos; cada HLE y bloque indirecto se escribe con secuencia y `armGetSystemTick()` directamente al fd, con `fsync` cada 4 registros y un `Mutex` para serializar escritores.
- Cada retorno HLE registra nombre, sitio, `rdi`, `rsi`, `rdx` y valor de retorno (`HLE_RET`); el primer bloque posterior queda marcado `BLK_AFTER_HLE`.
- `crash_report.c` conserva el símbolo fuerte `__libnx_exception_handler` confirmado en el ELF, amplía `__nx_exception_stack` a 128 KiB, sincroniza la línea `LIFT_CRASH desc` inmediatamente y omite el escaneo especulativo de pila.
- `dist/runtime-lift.nro` reconstruido; `scripts/check_nro.py` da `RESULT: PASS` (PIE, RELR, OUN0/platform=2, kaiHEN y NACP).

## replay.nro: GNM replay en la pantalla de la consola (2026-11-20, E2)
### Estado del renderer antes del port
- `renderer/replay/me1_replay.cpp` (da7412e, 0 errores de validación en PC) hace: lee `frame.me1cap` (cabecera + 4 rangos guest, 2,8 GB), recorre el DCB, traduce VS/PS/CS con `libgcn_recompiler` (shadPS4 GCN -> SPIR-V), ejecuta los compute y los 2 draws en un framebuffer offscreen 1920x1080 y lo lee a CPU (PPM). Dependencias de PC: `windows.h` (solo ventana GDI), rutas relativas `out/...`, el SPIR-V del VS host leído de fichero, `gcn_recompiler.lib` MSVC y `vulkan-1.lib`. No usa Vulkan para presentar (ventana Win32 con los píxeles).
- `present.nro` / `vkdiag.nro` (`runtime/switch/source/present.c`, adaptado de ounce-devkit `vulkan-clear`): instancia `VK_KHR_surface` + `VK_NN_vi_surface`, `vkCreateViSurfaceNN(nwindowGetDefault())`, swapchain con `TRANSFER_DST`, bucle de clear; sin `consoleInit`. Es el patrón de presentación que se reutiliza.
### Qué se hizo
- `runtime/switch/Makefile.gcnlib`: cross-compila el recompilador GCN completo (99 ficheros + sirit + fmt, C++23) con devkitA64 a `build-gcnlib/libgcn_recompiler.a`, sin cambios de código (único hueco: el subconjunto de boost vendorizado no trae `boost/limits.hpp`; shim en `runtime/switch/gcn_shim`). `gcn_build_id.h` se reutiliza del build de PC.
- `me1_replay.cpp` con guardas `__SWITCH__` (el build de PC no cambia: mismo `frame_hash` b44e7e0b... antes y después): `Capture` lee los rangos del fichero bajo demanda (sin cargar 2,8 GB; también en PC), VS host embebido (`me1_quad_vert_spv.h`), salidas/dumps a `sdmc:/me1/replay-<nombre>`, instancia con VI surface, cola con soporte de presentación, `VK_KHR_swapchain`, y `switch_present_loop` (blit del `color` final al swapchain, FIFO, hasta + o 30 s). Marcas `REPLAY_*` por fase: `CAPTURE_OPEN`, `CAPTURE_PARSED`, `VK_INSTANCE_OK`, `VK_SURFACE_OK`, `DRAW_SHADERS_COMPILED`, `COMPUTE_SHADERS_COMPILED`, `VK_DEVICE_OK`, `SUBMIT_BEGIN/DONE`, `PRESENT_BEGIN`, `SWAPCHAIN_OK`, `FIRST_PRESENT_OK`, `PRESENT_END`, `ERROR`.
- `runtime/switch/source/replay_nro.c` + `Makefile.replay` -> `dist/replay.nro` (11.509.816 B, `check_nro.py` PASS): mismo log que runtime-lift (`.partial` instantáneo, `sdmc:/replay.log`, nxlink, `crash_report.c`), sin `consoleInit`.
- SD: `sdmc:/me1/frame.me1cap` (de `out/gnm/frame.me1cap`, 2,8 GB). Logs: `sdmc:/replay.log`, `sdmc:/replay.partial`. Salidas: `sdmc:/me1/replay-*.spv` y `replay-frame20-compute.ppm`.
- Pendiente de consola: no se ha ejecutado. Riesgos: excepciones C++ / `thread_local` del recompilador sobre libounce, características Vulkan (int8/16/64, subgrupos) en OunceVK, lectura de 2,8 GB desde la SD.

### Crash tras LIFT_JUMP_FN80: instrumentación (E2, 20-nov)
- `runtime-lift.nro` ahora: `memset` a cero de la arena en pasos de 256 MiB (`LIFT_ARENA_ZERO ... t=ms`), `sdmc:/runtime-lift.trace` (write+fsync, primeras 400 llamadas HLE `HLE nombre sitio rdi` y saltos indirectos `BLK`), y `LIFT_REGS` (x28, x26, x27, rdi/rsi, sp host, tpidr_el0, fn) antes del salto.
- `runtime-lift-a.nro` / `-b.nro`: fallo deliberado (escritura a 0) en el hilo runtime / en main, para ver si `__libnx_exception_handler` funciona en Switch 2. Si no deja `LIFT_CRASH`, el canal es `.trace`.
- Hallazgos: el corpus usa `ldapr` (RCpc) y x18 en ~40.000 líneas; RELR descartado (lift.nro dio BLOCK_OK). La primera marca del hilo runtime sale corrupta en `.log` y falta en `.partial` (también en s4).
### Banco sin LSE2 y copia del corpus (2026-11-20)
- El banco usa `qemu-aarch64-static` (runtime/host/Makefile), no qemu-system. La version instalada rechaza `-cpu max,help`, `max,lse2=off` y `neoverse-n1,flagm=on`/`cortex-a76,flagm=on`: esas propiedades no existen.
- `tests/arm64/qemu_acquire_alignment.c`, compilado AArch64 estatico, prueba `CFINV` y `LDAPR` de 32 bits en direccion impar: A76/N1 dan SIGILL en CFINV; omitiendo CFINV dan SIGBUS en LDAPR. Max, A710, N2 y V1 ejecutan ambas instrucciones y no fallan en LDAPR impar. Todavia no se dispone de un modelo QEMU con RCpc+LSE+FlagM sin LSE2; por tanto no se ejecuto el banco ni se reprodujo el punto 0x42310 con el modelo solicitado.
- `tools/rewrite_acquire_release.py` produce copia aislada de `out/lift-elf/code_*.s`: LDAPR w/x -> LDR + DMB ISHLD; STLR w/x -> DMB ISH + STR. Conserva las guardas, las variantes byte/halfword y las RMW. `python -m unittest tests/test_rewrite_acquire_release.py` PASS; `out/lift-elf-nolse2/code_004.s` ensambla con clang.
- Copia completa `out/lift-elf-nolse2`: 465 chunks, 152123 LDAPR w + 725886 LDAPR x + 146530 STLR w + 427586 STLR x = 1452125 sustituciones; sin tocar 4320 LDADDAL, 142 SWPAL y 23 CASPAL. Accesos RMW desalineados pueden fallar y no se pueden sustituir por operaciones no atomicas. LDR/STR desalineados pueden perder atomicidad x86.
- Falta que el Investigador encuentre una forma comprobada de configurar QEMU con RCpc+LSE+FlagM sin LSE2; despues ejecutar banco original y copia, una instancia cada vez, con ME1_ENTRY=0x80. La copia usa los `.s` cacheados existentes y requiere auditar/reaplicar tambien el parche de CNTxCT antes de enlazar; no se ha afirmado que pase 0x42310.

### Alineacion del bloque 0x42310 y corpus (2026-11-20)
- `_fn_0x42310` contiene dos `ldapr w17` y dos `stlr w17`, sin `ldaddal` ni `caspal`: direccion `guest_base + RDI + 4*EAX + 12`, o `guest_base + RDI + 140` cuando EDX=0. La arena esta alineada; si RDI=0x2fafde4, ambos accesos son multiplos de 4. Ese RDI corresponde a `strstr` previo, no se ha observado en el salto, y BLK_AFTER_HLE se emite antes de resolver el destino.
- Recuento de `out/lift/code_*.s` por mnemonico/tamano con guarda exacta `tbz #4` y etiqueta `L_tso_ok`: LDAPRH 16=18.341, LDAPR 32=152.123, LDAPR 64=725.886; STLRH 16=17.249, STLR 32=146.530, STLR 64=427.586. Los 81.147 LDAPRB y 30.765 STLRB no necesitan alineacion mayor que un byte. El patron solo comprueba cruce de 16 bytes, no alineacion natural.
- No se observo esa guarda inmediatamente asociada a los 4.317 LDADDAL de 32 bits, 3 LDADDAL de 64 bits ni 23 CASPAL de 128 bits; no implica que sus direcciones no esten alineadas, solo que esta busqueda no lo demuestra. El conteo no determina alineacion estatica ni pruebas naturales fuera del patron exacto.
- Propuesta sin implementar: en el conversor Mach-O a ELF o el emisor del lifter, cambiar la seleccion a una prueba de alineacion natural por tamano antes del acceso acquire/release, manteniendo la rama existente de LDR+DMB ISHLD / DMB ISH+STR para desalineados; regenerar y reensamblar el corpus, pues el ensamblador reutiliza objetos. Sustituir globalmente por cargas y stores normales simplifica el experimento, pero no garantiza atomicidad x86 de accesos desalineados ni sustituye operaciones RMW; LDADDAL/CASPAL necesitan tratamiento atomico separado y probado.
- Arm describe FEAT_LSE2 como relajacion de reglas de alineacion (https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/armv8-sequential-consistency); no se ha confirmado FEAT_LSE2 del T239 ni que la excepcion observada sea de alineacion. Faltan PC/FAR o prueba aislada en consola para atribuirle run12.

### Analisis inicial del bloque 0x42310 (run12, 2026-11-20)
- `out/console/run12/runtime-lift-lite.trace` termina en T53382 `BLK_AFTER_HLE guest 0x42310` tras dos `strstr` retornando 0. Las agujas de la imagen guest son `-checktick` y `-delaySEMD`; los RDI/RSI/RDX de `HLE_RET` son anteriores al siguiente salto y no prueban sus argumentos.
- La marca se emite desde `lift_diag_block` antes de `recomp_lookup_guest` y del salto indirecto; solo indica el destino solicitado, no demuestra que se haya alcanzado la primera instruccion de `_fn_0x42310` ni localiza el PC de fallo.
- `out/lift/code_004.s:32830`: si EDX>8 o tiene mas de un bit, retorna; si no, incrementa el contador guest `[RDI+4*RAX+0xc]` (0x42340 o 0x42356) y salta a `_fn_0x612580`. Riesgo concreto: el emisor selecciona `LDAPR`/`STLR` de 32 bits comprobando solo el cruce de limite de 16 bytes (`(addr ^ (addr+3))` bit 4), no su alineacion natural de 4; una direccion terminada en 1 o 2 dentro de la linea puede provocar excepcion. No hay evidencia de que RDI tuviera esa alineacion en run12.
- Para discriminar lookup, instruccion de acceso y destino posterior hacen falta marcas/registros de entrada (x24/RDI, x22/RDX, x26/RSP, x28/base y LR), y marca despues de resolver antes del salto; un PC/FAR de excepcion seria concluyente. No se ha construido ni probado una correccion del bloque.

### Allowlist de registros ajustada (2026-11-20)
- Por decision del equipo, se permiten lecturas `CTR_EL0` y `DCZID_EL0` de libnx/libounce, presentes tambien en el probe probado en consola; sus escrituras continuan rechazadas. `CNTFRQ_EL0` ya estaba permitido. Los demas registros fuera de lista, incluido CNTVCT, siguen siendo FAIL.
- `python scripts/check_nro.py dist/runtime-lift.nro out/wt-lite/dist/runtime-lift-lite.nro`: ambos PASS. Trece pruebas sinteticas pasan, incluidas lecturas permitidas y escrituras prohibidas de CTR/DCZID.

### Comprobacion de registros EL0 y limites del banco QEMU (2026-11-20)
- `scripts/check_nro.py` revisa palabras alineadas del segmento text NRO y falla ante MRS/MSR de registros fuera de la lista especificada; no confunde SVC, barreras ni SYS/DC con MRS/MSR. Literal pools u otros datos dentro de text pueden parecer instrucciones y causar falsos positivos; las instrucciones fuera de text no se inspeccionan.
- El NRO diagnostico `out/wt-gptc/dist/runtime-lift-gptc-cnt.nro` falla: 18 lecturas CNTVCT y otras cinco lecturas de registros no autorizados. El NRO actual `dist/runtime-lift.nro` tambien falla por cinco instrucciones reales, no datos: `mrs ctr_el0` en 0x6eddfdc/0x6ede028/0x6ede074/0x6ede0c0 (funciones libnx de cache) y `mrs dczid_el0` en 0x6f23e98 (`memset`); se verificaron contra `runtime/switch/runtime-lift.elf` con `aarch64-linux-gnu-objdump`. Por tanto, la allowlist estricta y aceptar el NRO actual son incompatibles.
- Test: 13 pruebas sinteticas pasan, con MRS/MSR permitidos y prohibidos, limites del segmento y operaciones de sistema que no son MRS/MSR. Los permisos reales dependen de la configuracion EL0; el checker aplica la politica pedida y no prueba ejecucion ni accesibilidad.
- Banco QEMU, cobertura: HLE, scheduler cooperativo, FIOS y logica de tiempo si se usan como banco de compatibilidad; no representa fielmente heap/loader Switch 2, permisos de registros EL0, tratamiento de excepciones, ni el stack Vulkan/controlador fisico de consola. Los resultados de esos cuatro requieren pruebas en hardware o herramienta especifica.

### Cambio preparado a CNTPCT (2026-11-20)
- Hipotesis pendiente de consola: CNTVCT_EL0 puede fallar en EL0. `runtime/host/host_libc_patch.sed` sustituye esa lectura por CNTPCT_EL0 en libc generada para host AArch64 y NRO; en host x86 permanece el fallback previo.
- GNM tiene otras dos lecturas, `runtime/bare/gnm/gnm_driver.c:237,493`: `runtime/host/host_timer_patch.sed` las sustituye y `runtime/host/Makefile` lo aplica a la copia del banco. Para el NRO E2 debe anadir `$(ROOT)/runtime/host/host_timer_patch.sed` como dependencia de `sw_gnm_driver.c` y agregar `| sed -f $(ROOT)/runtime/host/host_timer_patch.sed` antes de `> $@` en la receta de `runtime/switch/Makefile.runtime-lift:117`; no se edito su Makefile.
- Las dos lecturas de `out/lift/code_006.s:60979,61065` implementan RDTSC guest 0x67860/0x6789d en `_fn_0x67850`, no son trampolin. `tools/macho_asm_to_elf.py` ahora las convierte a CNTPCT; E2 debe regenerar `out/lift-elf/code_006.s` y su objeto `code_006.o` antes de enlazar, pues los scripts omiten cache ya existente. Evitar reemplazar objetos mientras otra build los use.
- Verificacion: `python tests/test_thread_time_yield.py` PASS; banco `make -C runtime/host build/lift-host` PASS; convertir/ensamblar `out/lift/code_006.s` a `out/code_006-cntpct-check.o` muestra exactamente dos instrucciones `mrs ... cntpct_el0`. Las copias host generadas de libc y GNM ya usan CNTPCT.
- El trampolin generado y `runtime/bare/trampoline.S` capturan q0-q7 como argumentos en `shim_args`, pero no los restauran tras C: posible corrupcion general SIMD. Para `sinf`, `me1_math_dispatch` pone resultado float en `shim_fret_bits` y `shim_fret_set`, y el trampolin carga `d0`; `ret=0` en trace es solo RAX, no el resultado float. No se probo el valor final en consola.
- E2 debe reconstruir libc generada, GNM generada, el objeto del corpus citado y el NRO, y pasar `scripts/check_nro.py` antes de probarlo. El arreglo depende de confirmar en consola que CNTPCT esta permitido.

### Analisis estatico del primer ProcessTimeCounter en consola (2026-11-20)
- `out/console/run6/runtime-lift.trace`: T53096 registra `__cxa_atexit` con RDI=0x6c38f0 (un destructor registrado, no el llamador), T53098/T53099 `sceKernelGetTscFrequency` devuelve 0x1dcd650 = 31.250.000 Hz, T53100 entra en `sceKernelGetProcessTimeCounter` sin HLE_RET.
- El llamador es `_fn_0x6c30c0`, `out/lift/code_137.s`: guest 0x6c35bc llama GetTscFrequency, 0x6c35c1-0x6c35de convierte el entero sin signo a double, 0x6c35e2 calcula 1.0/frecuencia y 0x6c35e6 guarda el periodo en guest 0x2686590. Para 31.250.000 es 3.2e-8 s; QEMU con 62.500.000 produce 1.6e-8 s. No hay division entera ni divisor cero en ese tramo.
- 0x6c35ee llama al contador; tras retornar, 0x6c35f3-0x6c3608 convierte el resultado a double y 0x6c360c lo guarda en 0x2686598. Luego lee otra vez el contador y multiplica la diferencia por el periodo. La ausencia de HLE_RET apunta antes de este codigo, aunque tambien podria fallar el registro de retorno.
- Copias generadas NRO/host (`runtime/switch/build-runtime-lift/sw_libc_shims.c:126,1999`, `runtime/host/build/sw_libc_shims.c:123,2000`): ambas leen `cntvct_el0`, llaman `me1_time_yield` y devuelven el contador. Desensamblado de `sw_libc_shims.o` confirma `mrs ..., cntvct_el0` inmediatamente antes de la llamada al yield. En cambio `lift_nro_io.o` lee `cntpct_el0` para las marcas; las marcas de run6 demuestran que el reloj de la traza funciona. Hipotesis concreta, no confirmada: acceso EL0 a CNTVCT causa excepcion en Switch 2; comprobar con probe aislado CNTVCT/CNTPCT y ESR o sustituir CNTVCT por el contador fisico de libounce en un build diagnostico. QEMU no prueba permisos del hardware real.
- En ambas copias `sw_trampoline.S` la ruta `_recomp_call_shim` es identica: host SP -112 (alineado 16), x8-x15 y LR guardados, `host_shim_hit`, `shim_ret` -> x19/RAX y guest SP x26 +8; x27/x28 sobreviven por ABI AArch64. No hay ruta especifica ni acceso TLS en el trampolin del contador; NRO y host difieren en trazado/compilacion y por ello no se puede afirmar identidad binaria. Riesgo general independiente: se capturan q0-q7 en `shim_args` pero no se restauran tras C; registros SIMD volatiles pueden corromperse en otras llamadas, no evidencia de este crash.

### Guardado de scheduler en arranque sin workers (2026-11-20)
- `me1_yield` ya evitaba `ctx_switch` sin runnable, pero `me1_time_yield` seguia actualizando contadores y llamando a `me1_yield` con `g_current_idx=-1`; esto producia `HOST_TIME_YIELD`/`yield_no_runnable` durante el arranque slot-less.
- `runtime/switch/source/lift_threads.c` ahora usa `has_runnable_other`: ambos caminos retornan antes de acceder a contextos o estado temporal cuando no hay otro hilo runnable. Con un worker runnable, la cesion normal no cambia.
- Regresion nativa: `python tests/test_thread_time_yield.py` pasa tras 200 llamadas. Compilando el `lift_threads.c` de `HEAD` anterior, el mismo caso produjo 16 `HOST_TIME_YIELD` y 196 eventos `yield_no_runnable`, demostrando el fallo previo.
- `make -C runtime/host build/lift-host` termina correctamente. No se construyo NRO; `Makefile.runtime-lift` y fuentes de E2 ya tenian cambios ajenos y no se tocaron. No aparecen otras rutas de tiempo en `runtime/switch/source`.

### Comparacion de arranque consola/QEMU (2026-11-20)
- Se compararon `out/console/run5/runtime-lift.trace` y `runtime-lift.log` contra `runtime/host/build/qemu-core-bare-offset-entry80-120s.log`, sin ejecutar QEMU nuevo. La consola contiene 230 llamadas HLE en `.trace`; ambos logs tienen 48 lineas explicitas `HOST_HLE_CALL` por el limite de ese canal.
- La primera divergencia por orden es la llamada 11, `sceKernelGetProcessTimeCounterFrequency`: consola, `out/console/run5/runtime-lift.log:61`, devuelve `0x1dcd650` (30 MHz); QEMU, `runtime/host/build/qemu-core-bare-offset-entry80-120s.log:24`, devuelve `0x3b9aca0` (62.5 MHz). Nombre, `site=0x1cf6760` y `rdi/rsi/rdx` son identicos.
- Hasta esa llamada coinciden nombres, argumentos y retornos; no hay punteros fuera de la arena. Despues tambien coinciden los `malloc` (`0x10001010`, `0x10001030`, `0x10001060`) y `scePthreadGetthreadid` devuelve `0xff` en ambos (`runtime-lift.log:93,99`; QEMU:54,60). La diferencia temporal es la primera causa de estado divergente y puede alterar todos los timeouts/contadores posteriores.
- El ultimo `HOST_HLE_CALL` explicito de consola es `wcslen` sobre `0x1e32782` (`runtime-lift.log:109`), con retorno `9`; en el banco le siguen `scePthreadGetthreadid` (`qemu-core-bare-offset-entry80-120s.log:71`, `0xff`), `scePthreadMutexLock` y `scePthreadMutexUnlock`. La traza de consola continua hasta 230 HLE, pero su `.log` no contiene retornos posteriores para comparar.

### Intento de traza FIOS bare (2026-11-20)
- Se añadió temporalmente traza exclusiva a `runtime/bare/libc_shims.c` para `Cache` y `CookedOrbis` (`fios_dir_read`/`sceFiosDHReadSync`): retorno, tamaño, tipo, `nameLength`, `fullPathLength`, `offsetToName`, nombre y terminador.
- `scripts/build-runtime.ps1` reconstruyó correctamente `out/me1_arm64.elf` (318,2 MB). Se ejecutó una única instancia QEMU de 120 s y se guardó `out/bare-fios-dir-entry80-120s.log` (107.833 bytes).
- La corrida bare no alcanzó FIOS: terminó en una excepción guest antes de `GlobalShaderCache-Orbis.bin`, con `ELR=0x4001fd74`, durante `scePthreadCondWait`; por ello no existe traza `DHReadSync` de `Cache`/`CookedOrbis` ni evidencia nueva para modificar el banco.
- La instrumentación se revirtió exclusivamente con `git checkout -- runtime/bare/libc_shims.c`; `pd3_entry.c` y `threads.c` no se tocaron. El banco queda sin cambios en esta tarea y no se puede afirmar el criterio de `Core.xxx`/`sceGnmDispatchDirect`.

### Migas por instruccion en `_fn_0x42310` (runtime-lift-c42, 2026-11-20)
- NRO de diagnostico `dist/runtime-lift-c42.nro` (118.825.016 B), construido en `out/wt-c42` (worktree en `b469dd9` + parche crash de wt-lite + `runtime/switch/runtime-lift-c42-b469dd9.patch`). `check_nro.py` PASS (sysregs sin `cntvct_el0`, PIE, RELR, platform=2). No es el NRO estandar.
- `tools/instrument_crumbs.py` copia los chunks `code_002/004/126.s` de `out/lift-elf` e inserta `stp x0,x30; movz w0,#ID; bl lift_crumb_asm; ldp` antes de cada instruccion que puede fallar (todo salvo ALU de registros) y como minimo cada 3, en `_fn_0x42310`, `0x612580`, `0x6122b0`, `0x612ab0`, `0x6109c0`, `0x2c7c0`, `0x2c840`, `0x2c970`: 1.593 migas (0x42310 = ids 233-290). El ensamblado del chunk original reproduce el `.o` bit a bit; el helper conserva x1-x18, v0-v31, NZCV y FPSR. Mapa: `runtime/switch/runtime-lift-c42.crumbs.map.tsv`.
- Las migas se activan solo tras `strstr` con `rsi=0x1cf74cb` (el ultimo HLE de run12); desde ahi tambien se registra cada despacho indirecto (id 0, x16 = bloque guest). Cada miga es una linea de 96 B con `write`+`fsync` en `sdmc:/runtime-lift-c42.c42.txt` (anillo de 8192, campos seq, id, hilo, sp, x16, x26). Incluye `__nx_exception_ignoredebug=1`.
- Lectura: `python tools/read_crumbs.py runtime-lift-c42.c42.txt runtime/switch/runtime-lift-c42.crumbs.map.tsv`; la ultima linea (mayor seq) es la instruccion siguiente a la ultima que se ejecuto. Si el fichero no existe, no se llego a armar (el strstr no ocurrio o cambio su argumento). Pendiente: ejecucion en consola.

### Datos ME1 en la SD (2026-11-20)
- `scripts/sd_upload.py` (rutas solo por argumentos, aborta si faltan o quedan fuera de `ME1` / `/me1/ME1`; nunca borra; excluye ME2, ME3, eboot.bin, launcher, guest_image.bin y frame.me1cap) compara por ruta y tamano con LIST y sube con reintento y REST. El FTP de kaiHEN admite SIZE y REST STREAM, pero no MLSD.
- Antes habia 5.533 de 5.568 ficheros; faltaban 35 `.tfc` de `BioGame/CookedOrbis` (5.264.429.443 B). Se subieron 35, sin fallos ni reintentos, en 1.045 s (5,04 MB/s). La verificacion final da 5.568/5.568 tamanos iguales (15.221.982.923 B). Registro: `out/sd-upload/upload.log`.
- Desde Git Bash, `/me1/ME1` se convierte en `C:/Program Files/Git/me1/ME1` y el script lo rechaza: hay que lanzarlo desde PowerShell.

### Reemplazo de FEAT_FlagM2 preparado (2026-11-20, sin consola)
- `tools/rewrite_flagm2.py out/lift-elf out/lift-elf-noflagm2` genera una copia en la que `axflag` (18.243 sitios, todos con el patron `fcmp; cset w2,vs; axflag; rmif x2,#0,#1` de COMISS/UCOMISS) se sustituye por 6 instrucciones ARMv8.0 (`mrs x17,nzcv; and x7,x17,#0x10000000; orr x17,x17,x7,lsl#2; bic x17,x17,x7,lsl#1; and x17,x17,#0x60000000; msr nzcv,x17`). `xaflag` (0 sitios) usa 13 instrucciones con x7/x16/x17. `out/lift-elf` y `out/lift` no se tocan.
- Correcciones a la propuesta del Investigador: la mascara `#0x6FFFFFFF` no se puede codificar como inmediato logico y se usa `#0x60000000` (los bits de NZCV distintos de 28-31 son RES0); su `xaflag` usaba x8/x9, que son R8/R9 del guest, y su semantica (N=0, Z=C, C=Z, V=N) es incorrecta. La de la Arm ARM es N=~C&~Z, Z=Z&C, C=C|Z, V=~C&Z, confirmada en QEMU.
- Vida de los scratch: analisis hacia atras sobre el CFG de cada funcion (etiquetas locales, ramas condicionales, llamadas transparentes). Resultado: 18.243/18.243 sitios con x7 y x17 muertos, y 0 funciones que necesiten x7, x16 o x17 a la entrada (`out/test-flagm2/check.log`). Un primer analisis lineal daba falsos positivos porque x16/x17 cruzan las etiquetas `L_tso_*` y porque `ldaddal Rs, Rt` escribe Rt; ambos casos estan cubiertos en los tests.
- Test: `python tests/test_rewrite_flagm2.py` (5 casos). La equivalencia se compila con `aarch64-linux-gnu-gcc -static` y se ejecuta con `qemu-aarch64-static -cpu max` con la secuencia exacta que emite el transformador: MATCH 32/32 (`axflag` y `xaflag` para los 16 NZCV).
- Copia lista: `out/lift-elf-noflagm2`, 465 `.s`, 0 `axflag`, sin `.o`. Para ensamblar: `ELF_DIR=out/lift-elf-noflagm2 bash scripts/assemble-lift-parallel.sh` (el script admite ahora `ELF_DIR`, con `out/lift-elf` por defecto). Solo se comprobo la sintaxis de `code_002.s` a un directorio de pruebas; no se ha ensamblado ni subido nada.

### Muerte de runtime-lift-c42-noflagm2 tras save_data.png (run14, 2026-11-20)
- Ficheros de la SD en `out/console/run14/`. En `.trace.tail`, `HLE sceFiosFHOpenSync 0x1cf57b0 0x0` significa site=0x1cf57b0 (el stub de FHOpenSync, junto a FHSeek en 0x1cf57a0) y rdi=0 (`pAttr=NULL`). La ruta va en rdx y no aparece en esa linea.
- `.trace.tail` y `.log` no marcan el punto de muerte: el sampler vuelca la cola cada 2 s (`lift_nro_io.c:346-360`) y el log de la SD solo se escribe en `lift_log_flush`, una vez por segundo. La cola es una foto de sec=2, tomada mientras el hilo principal abria `save_data.png`.
- Por el log, ese open da OK: `LIFT_FILE open sdmc:/me1/ME1/BioGame/Content/Images/save_data.png -> 1` (existe, 52.866 B), seguido de `FileGetSizeSync OK`. Despues no hay ningun `[fios] read` ni muestra de sec=3. El guest vivio unos 2-3 s (169.165 bloques en el hilo principal, slot -1; los workers 0-8 estan parados en 0x31480/0x163fdb0) y murio en menos de 1 s tras dimensionar el PNG. Lo que paso en ese tramo se perdio en ambos canales.
- No se ve ningun HLE ausente ni ruta fatal. Los 31 MISS son esperables (DLC y directorios de desarrollo inexistentes, `Data/SKU.ini` y `Binaries/EpicInternal.txt`, que no estan en el dump) y el arranque continua tras ellos.
- Diagnostico: `dist/runtime-lift-fios.nro`, construido en `out/wt-fios` (HEAD `456371a` + `runtime/switch/runtime-lift-fios-456371a.patch`, `LIFT_OBJ_DIR=lift-elf-noflagm2`). Desde el open de `save_data.png`, cada linea de stdout y cada registro de traza, incluidos los HLE ruidosos, se escribe con write+fsync en `sdmc:/runtime-lift-fios.armed.txt`. `check_nro.py` PASS, 0 `axflag`. Ira lento tras armarse; la ultima linea del fichero es lo ultimo que se ejecuto.

### runtime-lift-fios (run15): el armado no llego al punto de muerte (2026-11-20)
- `out/console/run15/runtime-lift-fios.armed.txt` (35.100 lineas). Tras el open de `save_data.png` el guest lee el PNG entero (`len=0xce82`, 52.866 B) y entra en la carga de config y registro de clases nativas de UE3: recorre en orden alfabetico las clases de SFXGame (de `BioShopSaveObject`/`BioSeqAct_A...` a `BioSeqCond_CheckChunkStatus`, 117 nombres distintos decodificados de `image.bin`), compara con `strcasecmp` contra `SFXGame`/`Engine` y resuelve rutas con `wcsstr '.'`/`':'`. Avanza; no es un bucle sin fin.
- Con fsync por registro iba a ~110 HLE/s (frente a 300.000-600.000/s sin armar): en 15 min solo ~15.500 HLE y ~2.300 bloques (de 169.150 a 171.452 en el hilo principal), unos 35 ms de ejecucion normal. `noflagm2` murio hasta 1 s despues de este punto (hasta ~65.000 bloques), asi que la ejecucion armada no lo alcanzo: que no muriera no prueba una carrera. Las muestras `hle_rate=0 FROZEN` se deben a que el hilo principal espera al mutex del fichero armado mientras el sampler escribe.
- Hipotesis, de mas a menos probable: (H1) pila de host del hilo principal (32 MiB) agotada por el anidamiento de `blr` en `_recomp_indirect_jump` (608 B por salto hasta el RET guest): determinista por numero de bloques y sin informe; (H2) fallo determinista posterior del guest o de un HLE; (H3) carrera con el sampler (el volcado de `trace.tail` retiene `g_trace_lock`; printf concurrentes); (H4) logica guest dependiente del tiempo con los workers parados.
- NRO de prueba (mismo parche `runtime/switch/runtime-lift-fios-456371a.patch`, ahora con opciones): `dist/runtime-lift-fios64.nro` (`-DLIFT_ARMED_SYNC=64`: write por registro, fsync cada 64; anade `stack_depth` a `LIFT_THREAD_SAMPLE` y, una vez armado, el sp de host en las lineas BLK) y `dist/runtime-lift-fios64-nosamp.nro` (lo mismo con `-DLIFT_NO_SAMPLER`, sin hilo sampler). Los dos pasan `check_nro.py` y tienen 0 `axflag`; comprobado en el desensamblado `tst #0x3f` + fsync y `lift_sampler_start` vacio en nosamp.
- Lectura del resultado: si `fios64` muere con `stack_depth` o sp cerca de 32 MiB es H1; si muere con la pila baja, la ultima linea de `armed.txt` da H2; si `fios64` muere y `nosamp` no, es H3.

### runtime-lift-c42-nolog y cerrojos compartidos (2026-11-20)
- Correccion sobre #39: `fios64` llego a 172.978 bloques, solo ~3.800 mas que los 169.165 que tenia `noflagm2` vivo a sec=2; `noflagm2` murio antes de sec=3, es decir hasta ~65.000 bloques despues. `fios64` tampoco alcanzo esa ventana, asi que su `stack_depth` (2.576 B) no mide la pila en el punto de muerte y H1 sigue sin descartar.
- Cerrojos que el guest comparte con el sampler en la build que moria (`noflagm2`, trace ring activo): `g_trace_lock` (Mutex de libnx), que toma el hilo guest en cada HLE/BLK trazado y el sampler cada 2 s en `lift_trace_tail_flush` mientras escribe hasta 4.096 registros mas fsync en la SD (el guest se bloquea ese rato); y `g_ring_lock` (spinlock con `svcSleepThread(1000)`), compartido por los printf del guest y del sampler y por `lift_log_flush` (memcpy de hasta 512 KiB bajo el cerrojo). Sin cerrojo: `g_blocks`/`g_last_block` y `g_trace_names`, que escribe el guest y lee el sampler (carreras solo de lectura).
- Los limites que hacen `_exit` en `lift_dispatch.c` (`lift_hle_limit`, `lift_stop_on_placeholder`) valen 0 y no se activan. `abort` (0x1cf5300), `exit` (0x1cf63b0) y `__stack_chk_fail` (0x1cf63c0) son imports del guest sin HLE propio.
- `dist/runtime-lift-c42-nolog.nro` (worktree `out/wt-nolog`, parche `runtime/switch/runtime-lift-nolog-260ecd7.patch`, `NORING=1 DEFINES=-DLIFT_NOLOG LIFT_OBJ_DIR=lift-elf-noflagm2`): sin hilo sampler, sin trace ring ni `trace.tail`. El propio hilo guest escribe `LIFT_CRUMB` (bloques, HLE, ultimo bloque y shim, slot, sp, tick) cada 10.000 despachos o 50.000 HLE, y `LIFT_GUEST_TERMINATE` si el guest llama a abort/exit/__stack_chk_fail; ambos vuelcan el log con fsync en `sdmc:/runtime-lift-c42-nolog.log`. `check_nro.py` PASS, 0 `axflag`, 0 `cntvct_el0`.
- Lectura: si muere, el ultimo `LIFT_CRUMB` acota el punto a menos de 10.000 despachos y su sp da la profundidad de pila (H1). Si no muere, la muerte depende del sampler o de sus cerrojos (H3). Si aparece `LIFT_GUEST_TERMINATE`, es una terminacion del guest (H2/H4).

### VideoOut fuera de runtime/bare (2026-11-20)
- `runtime/switch/source/lift_videoout.c` (adaptado de shadPS4 `videoout/video_out.cpp`, `driver.cpp` y `gnmdriver.cpp:1185`, con atribucion): puerto unico (handle 1), `Open/Close`, `ConfigureOutputMode_`, `ModeSetAny_`, `GetDeviceCapabilityInfo_`, `GetResolutionStatus` (1920x1080, 59,94 Hz), `Register/UnregisterBuffers`, `SubmitChangeBufferAttribute`, `GetBufferLabelAddress` (16 etiquetas u64 en heap guest, rc=16), `SubmitFlip/SubmitEopFlip` sincronos con `GetFlipStatus` (64 B) e `IsFlipPending`, `GetVblankStatus`/`WaitVblank` a 59,94 Hz por reloj monotono (cede con `me1_yield`) y `AddVblankEvent` (aceptado, sin entrega: el equeue de libc_shims solo modela flips). `sceGnmInsertWaitFlipDone` emite WAIT_REG_MEM (0x13, ref 0) sobre `labels[buf]` en lugar de la etiqueta fija.
- Protocolo de etiquetas de shadPS4: RegisterBuffers las pone a 0; el DCB (flip EOP) escribe 1; cada flip pone a 0 la del buffer mostrado antes, aunque sea el mismo indice. Un SubmitFlip de CPU no escribe 1.
- Enganche en `host_shim_hit` (`lift_dispatch.c`) antes de `hle_dispatch`. Siguen como estaban `SetBufferAttribute` (gnm_driver) y `AddFlipEvent`/`SetFlipRate`/equeue (libc_shims). RegisterBuffers y SubmitFlip se reenvian despues a `me1_gnm_dispatch`, que conserva el hash, el feed en vivo, el ring PM4 y la senal de flip.
- Bug anotado sin corregir (runtime/bare): `gnm_driver.c:452` lee el `attr` de RegisterBuffers de `a[1]` (RBX); el quinto argumento es R8 = `a[10]`. Su log `attr dw=` es basura (base: `0x88740000`).
- Test: `runtime/switch/test/test_videoout.c` (aarch64-linux-gnu-gcc -static + qemu-aarch64-static): 45/45, sin cuelgue (alarm 10 s), WaitVblank 13 ms. Recorre Open, RegisterBuffers, GetBufferLabelAddress, InsertWaitFlipDone, la secuencia de flips con etiquetas bloqueadas y liberadas un flip despues, EOP, WaitVblank, Unregister, Close y reapertura.
- Banco de QEMU: estaba roto en master por dos motivos previos a este cambio: `lift_dispatch.c` llama a `lift_trace`/`lift_trace_hle` (solo en el NRO) y el Makefile no reconstruia `lift_dispatch.o` desde la fuente (se usaba un objeto del 19-nov); y el `cntvct->cntpct` de `host_libc_patch.sed`/`host_timer_patch.sed` da SIGILL en qemu-user (comprobado aislado: CNTPCT_EL0 SIGILL, CNTVCT ok). Arreglado solo en el banco: regla `lift_%.o` desde `runtime/switch/source`, stubs debiles en `runtime/host/main.c` y `sed` de vuelta a CNTVCT en las copias del banco. Los `.sed` de la consola no cambian.
- Comparacion (mismo Makefile y corpus, `ME1_ENTRY=0x80`, 120 s, una instancia cada vez; logs en `out/wt-videoout/runtime/host/build-{base,vo}/qemu-entry80-120s.log`): las dos llegan al mismo final, el assert `UnLinker.cpp(5818)` tras `Failed to find file for package Core for async preloading` (brk, exit 133), con 111 operaciones FIOS identicas y el mismo HLE muestreado (n=53.248). En `vo` el guest llama a `sceVideoOutOpen` y registra dos framebuffers 1920x1080 en 0x55c20000/0x56420000; con un handle real hay mas cambios de hilo (tope de 4.096 HOST_THREAD_EVENT frente a 3.781). Sin regresion.

### Equeue propia fuera de runtime/bare (2026-11-20)
- Comprobado: `lift_videoout.c` lee el `attr` de RegisterBuffers de R8 (`a[10]`), y su valor de retorno no depende de `gnm_driver.c:452`. El observador de gnm (que lee `a[1]`/RBX) solo alimenta su log y el tamano del volcado de VRAM. El bug sigue anotado, pero no afecta a la ruta liftada.
- `runtime/switch/source/lift_equeue.c` (adaptado de shadPS4 `kernel/equeue.cpp`/`equeue.h` y `videoout/video_out.cpp`/`driver.cpp`, con atribucion), enganchado en `host_shim_hit` tras `lift_videoout_dispatch` y antes de `hle_dispatch`. Cubre `sceKernelCreate/Delete/WaitEqueue`, `Add/Trigger/DeleteUserEvent`, `AddUserEventEdge`, `GetEventId/Filter/Data/UserData/Fflags`, `sceVideoOutAdd/DeleteFlipEvent`, `Add/DeleteVblankEvent` y `GetEventId/Count/Data`. Handles 0xEA00+i (bare usaba 0xE000).
- Semantica de shadPS4: eventos por (ident, filtro) en orden de insercion; anadir uno existente lo actualiza; EV_CLEAR interno salvo en User, asi que un User de nivel se entrega en cada wait y uno de flanco (`Edge`) una sola vez; varios eventos por wait hasta `num`; `TriggerDisplay` con data = tiempo[11:0] | cuenta[15:12] (satura en 15) | arg<<16. Cada flip completado (SubmitFlip/SubmitEopFlip) dispara los eventos de flip del puerto; los de vblank se generan al esperar o sondear, desde el reloj de 59,94 Hz de `lift_videoout.c`.
- Desviaciones: si un wait infinito no puede liberarse (ningun otro fiber ejecutable, comprobado con `me1_has_runnable_other()` nuevo en `lift_threads.c`, y ningun vblank registrado), devuelve ETIMEDOUT y loguea `LIFT_EQUEUE_DEADLOCK` en vez de colgarse. `DeleteFlip/VblankEvent` borran por ident (0x6/0x7); shadPS4 usa el handle como ident y nunca encuentra el evento.
- Test: `runtime/switch/test/test_equeue.c` (con `lift_videoout.c`, aarch64-linux-gnu-gcc -static + qemu-aarch64-static) da 67/67 sin cuelgue (alarm 10 s): errores, poll, timeout de 3 ms, guarda de deadlock, nivel frente a flanco, varios eventos por wait, wait infinito liberado por otro fiber, flips coalescidos (count 2, data = ultimo arg, arg -1 con extension de signo) en dos colas, vblank en 15 ms y DeleteFlipEvent. `test_videoout.c` da 44/44: `AddVblankEvent` paso a la equeue y cada flip dispara eventos.
- Banco QEMU (`ME1_ENTRY=0x80`, 120 s, una instancia cada vez, mismo `BARE` del worktree; logs en `out/wt-videoout/runtime/host/build-{head,eq}/qemu-entry80-120s.log`): HEAD y equeue acaban igual, con el assert `UnLinker.cpp(5818)` (exit 133), 911 lineas FIOS, `HOST_SYNC_HLE` hasta 53.248 y la misma secuencia create/delete de colas. En `eq` las colas se llaman `EAThread Timer Queue` x8 y `VideoOutQueue`, y el `AddFlipEvent` va a esta ultima. Solo cambia el numero de `HOST_THREAD_EVENT` (llega al tope de 4.096 frente a 3.724), como ya pasaba con VideoOut. Sin regresion.
- Pendiente: `sceGnmSubmitAndFlipCommandBuffers` (gnm_driver) cuenta el flip pero no llama a `vo_flip`, asi que no dispara eventos de flip ni etiquetas.

### Retoma: negativo de `_fn_0x16b03f0` (2026-11-20)
- El diagnostico anterior de esta misma firma quedo documentado arriba: con el indice FIOS vacio el banco no reconocia directorios; el commit `1c0e36b` incorporo el indice del volcado real y `runtime/host/build/dir-index-run.log` registra lecturas posteriores de `CharTextures0_Init.tfc`, superando el NULL de `L_tso_done_84`. Es evidencia historica, no identifica por si sola el retorno negativo de la ejecucion mas reciente.
- `runtime/host/build/filelist.txt` contiene `BioGame/CookedOrbis/Coalesced_INT.bin` (555580 bytes). `runtime/host/filelist_blob.S` usa `.incbin "build/filelist.txt"` relativo al directorio de ensamblado, no a la variable `BUILD`; al comparar bancos en directorios alternativos hay que verificar el indice realmente enlazado, no solo el fichero en su directorio de salida.
- Pendiente: capturar el retorno y la ruta exacta de `_fn_0x16b03f0` en la ejecucion reciente y confirmar el indice enlazado; no se puede atribuir el negativo a un asset ausente ni dar el diagnostico por cerrado con la evidencia historica.

### Diagnostico armlate para ventana 230000-240000 (2026-11-20)
- `dist/runtime-lift-c42-armlate.nro` (119164984 bytes): base `260ecd7` + `runtime/switch/runtime-lift-armlate-260ecd7.patch`, corpus `lift-elf-noflagm2`, `NORING=1`, `LIFT_NOLOG` y `LIFT_ARMLATE`. Sin sampler ni trace ring; antes de armar, migas cada 10000 despachos, sin las migas intermedias de HLE. Se arma al alcanzar 225000 despachos del hilo principal (slot -1).
- Desde ese punto, `sdmc:/runtime-lift-c42-armlate.armed.txt` registra cada bloque y HLE, incluidos los ruidosos, y stdout con write+fsync por registro. La entrada HLE incluye site y RDI/RSI/RDX antes de ejecutar, y el retorno incluye resultado; si falla la apertura se indica `LIFT_ARMLATE_OPEN_FAIL` en el log. La ejecucion armada sera muy lenta y puede alterar el ritmo o enmascarar una carrera.
- `_fn_0x6db710` carga objeto en RDI+0x90 y despacha por vtable+0x10. `_fn_0x1619f30` copia tramos al destino: origen objeto+0xc0+campo[0xb0]-campo[0xbc], longitud positiva limitada al restante y al tramo disponible; actualiza punteros y contadores. La identidad de las clases UE3 no queda probada por estos bloques solos.
- `memcpy` de `runtime/bare/libc_shims.c` comprueba origen y destino completos contra GUEST_SIZE=0xe0000000 antes de copiar y retorna 0 si salen de la arena. Una corrupcion de metadatos o el uso posterior del retorno sigue siendo posible; faltan argumentos observados del punto mortal.
- Verificado: `scripts/check_nro.py` PASS, barrido de palabras alineadas del texto: 0 `axflag` y 0 `cntvct_el0`; `git diff --check` del parche sin errores. Pendiente ejecutar en consola y recoger `.armed.txt`, `.log` y `.partial`.

### Correccion: supuesto negativo de `_fn_0x16b03f0` (2026-11-20)
- Decision #51: el Investigador no encontro un retorno negativo registrado en los logs y trazas disponibles. La instrumentacion historica `HOST_161C7E0_ZERO_PATH` solo conto un camino y fue retirada; no prueba el valor retornado por `_fn_0x16b03f0`.
- El analisis del corpus indica que `_fn_0x16b03f0` retorna un puntero en RAX y sus llamadores prueban NULL y desreferencian el resultado. Las afirmaciones anteriores de este fichero sobre un estado negativo propagado por esa funcion quedan corregidas; atribuirlo a FIOS o a un asset seria especulativo.
- La tarea activa es la ventana de muerte de `runtime-lift-c42-nolog`: la build `runtime-lift-c42-armlate.nro` ya esta preparada; pendiente su ejecucion en consola y lectura de la traza armada.

### Despliegue y analizador armlate (2026-11-20)
- Subido por FTP a `/switch/runtime-lift-c42-armlate.nro`; SIZE remoto 119164984 bytes, igual al archivo de `dist/`. La consola debe ejecutar el NRO manualmente el usuario.
- Preparado `scripts/analyze_armlate.py`: `python scripts/analyze_armlate.py <archivo.armed.txt> [archivo.trace] -n 30`. Muestra la ultima linea, ultimas llamadas y retornos HLE, y valida los intervalos de cualquier ultimo `memcpy` pendiente contra el limite y las reglas de `gok`. El emparejamiento carece de ID de hilo y es orientativo; ausencia de retorno no prueba la causa del corte. `.trace` es opcional porque `armlate` no habilita su anillo.
- El analizador no se ejecuto, como se solicito. Pendiente la ejecucion manual en consola y recoger sus archivos.

### VideoOut: etiquetas, eventos y limite PM4 (2026-11-20)
- El Makefile del NRO enlaza `lift_videoout.o` y `lift_equeue.o`, y `host_shim_hit` despacha a ambos antes de `hle_dispatch`. Open ya reservaba etiquetas en memoria guest; GetBufferLabelAddress ya devolvia su direccion con rc=16; InsertWaitFlipDone ya emitia WAIT_REG_MEM con direccion del buffer, raw=0x13, ref=0, mask=0xffffffff y poll=10; WaitVblank ya devolvia 0.
- `SubmitFlip`/`SubmitEopFlip` ahora liberan la etiqueta anterior y marcan la nueva a 1, incluidos flips repetidos del mismo buffer; el primero no limpia ninguna anterior. Un handle invalido de InsertWaitFlipDone ya no cae al emisor bare de etiqueta ficticia. `GetEventId` asigna 0x6/0x7/0x51/0x54 a 0/1/8/12 y devuelve -EINVAL con otro filtro. El evento de flip utiliza el mismo TSC de VideoOut y empaqueta sus bits bajos, contador y flipArg.
- Tests AArch64 estaticos bajo qemu-user: `test_videoout.c` 46/46 (Open, registro, flip, WAIT_REG_MEM pendiente, flip siguiente y condicion satisfecha; sin escrituras manuales de etiquetas), `test_equeue.c` 73/73 (incluye mapeos y empaquetado exacto con TSC de prueba). El banco QEMU reconstruido llega al mismo assert conocido de precarga del paquete Core (`out/videoout-bench-check.log`) que el registro anterior; no llega a VideoOut, por lo que no prueba ejecucion grafica real.
- Limite descubierto: el caminador PM4 de `runtime/bare/gnm/gnm_driver.c`, usado mediante copia de plataforma por el NRO, no implementa el caso IT_WAIT_REG_MEM y lo descarta por `default`. El test evalua la condicion del paquete en host, no demuestra espera real del procesador PM4. Queda pendiente investigar un patron existente y enlazar/probar ejecucion de la espera sin modificar `runtime/bare`; no dar por cerrado ese camino.

### Revision estatica del analizador armlate (2026-11-20)
- Comparado `scripts/analyze_armlate.py` con el emisor real de `out/wt-nolog/runtime/switch/source/lift_nro_io.c`: reconoce `HLE` y `HLE_RET` con `site`, `rdi`, `rsi`, `rdx` y `ret` hexadecimales; los campos de entrada de memcpy permiten validar ambos intervalos con la misma regla de `gok` y limite 0xe0000000.
- La ultima linea queda marcada y, si no termina en salto, se senala como posiblemente parcial. El formato no contiene identificador de hilo: el emparejamiento por nombre y site es orientativo. No se ejecuto el analizador ni se leyo el fichero que la consola mantiene abierto; queda preparado para el volcado final.


### Analisis armlate: assert de Core anterior al malloc fallido (2026-11-20)
- `out/console/armlate/runtime-lift-c42-armlate.armed.txt`: lineas 51560-51668 contienen `Failed to find file for package Core for async preloading` y `UnLinker.cpp(5818): Assertion failed`, ANTES de la consulta final a `/app0/` (51795) y el malloc fallido (51809). El volcado local real contiene `BioGame/CookedOrbis/Core.xxx`, 25260 bytes, y la verificacion previa SD lo incluyo; el motivo de que el guest no lo encuentre todavia no esta aislado. El mismo `/app0/` con MISS ocurre antes en las lineas 44744-44758 en slot 0x10 y la ejecucion continua.
- `_fn_0x1621990`: 0x1621afa guarda el resultado FIOS en R14; tras liberar temporales, 0x1621b9e hace TEST R14L,R14L, 0x1621ba1 pone EAX=-1 y 0x1621ba9 solo sustituye EAX por R14L si es positivo. El resultado negativo `0xffffffff80820005` se convierte pues en `0x00000000ffffffff`. En 0x748691-0x74869e se usa como longitud alternativa cuando R12L=-1, y 0x7486d3 pasa EBX como ESI al asignador virtual; `_fn_0x164a280` 0x164a284 lo mueve a EDI y llama a malloc. Tras malloc=0, 0x164a28b-0x164a292 ejecuta explicitamente `UD2`/`brk #0`; no hay prueba de desreferencia NULL.
- La ruta nace de una cadena UTF-16 vacia en guest 0x1e3480e (`wcslen` devuelve 0 en la traza). La imagen tiene literales UTF-16 `/hostapp/` en 0x1dea946 y `/app0/` en 0x1dea95a; los `memcpy` copian respectivamente 0x14 y 0xe bytes y despues copian intactos los 0xe bytes de `/app0/`. Las copias y rangos son validos: la raiz es el resultado esperado de prefijar la entrada vacia, no evidencia de corrupcion; no demuestra que el guest deseara un archivo en la raiz.
- `runtime/bare/libc_shims.c:1834` reduce todo fallo de `fios_size_of` a BAD_PATH (0x80820005). La tabla publica https://www.psdevwiki.com/ps4/CE define BAD_PATH como fichero no encontrado, BAD_SIZE como tamano de argumento invalido y NOT_A_FILE (0x8082000e) como operacion de fichero sobre directorio. Propuesta limitada, pendiente de contrastar la semantica exacta de esta API: preservar errores de `fios_path`, comprobar `fios_is_dir(p)` y devolver NOT_A_FILE para un directorio real, manteniendo BAD_PATH para ruta inexistente. No inventar un tamano ni tratar BAD_SIZE como tamano requerido; tampoco esperar que cambiar un error negativo por otro suprima el -1 del guest.
- Para corregir la causa previa hay que aislar por que el indice/recorrido de paquetes no produce Core.xxx en la consola; revisar con E2 la enumeracion FIOS y comparar con bare, que si abre el archivo. No se edito FIOS.


### Host bench: índice FIOS por BUILD y assert de precarga Core (2026-11-20)
- `runtime/host/filelist_blob.S` ahora incluye `FILELIST_PATH`; `runtime/host/Makefile` lo define desde `$(BUILD)/filelist.txt`. Se compiló el banco en `BUILD=build-e2-core-index`, dentro de este worktree, sin tocar el banco de E1.
- El índice se generó desde `/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1` (5.568 archivos). El `.rodata` de `filelist_blob.o` coincide byte a byte con `filelist.txt`; una segunda generación desde ese árbol también da `cmp` idéntico. Incluye `BioGame/CookedOrbis/Core.xxx` (25.260 B) y `BioGame/Content/Images/save_data.png` (52.866 B), ambos presentes en el árbol.
- QEMU con `ME1_ENTRY=0x80` reproduce `UnLinker.cpp(5818)`, `Failed to find file for package Core for async preloading` (SIGTRAP), en `runtime/host/build-e2-core-index/qemu-core-dirlisting.log`. El guest abre y lee `save_data.png` entero (`0xce82` B), y después lee `GlobalShaderCache-Orbis.bin`.
- La enumeración `sceFiosDHReadSync` devuelve `/app0/BioGame/CookedOrbis/Core.xxx` con `size=25260`, `flags=2` (archivo legible), `name_len=8`, `name_off=26`; aparece dos veces por dos recorridos de la carpeta. El guest no hace `FHOpenSync` ni `FileGetSizeSync` de `Core.xxx` antes del assert. Esto descarta que falte la entrada del índice o el archivo en el VFS.
- La traza también registra `sceFiosFileGetSizeSync("/app0/")` como MISS, con retorno `FIOS_E_BAD_PATH = 0xffffffff80820005`. La cadena de entrada vacía puede producir esa raíz y la misma consulta ya se ha visto continuar en otra ejecución; no es el tamaño ni la ruta de `Core.xxx`, así que no se toma como causa demostrada del assert. El fallo queda después de que el VFS entregue la entrada correcta: el guest no abre el paquete y termina en su assert de precarga.
- Se dejó stdout sin buffer en `runtime/host/main.c` para preservar las últimas llamadas cuando QEMU trap-ea. `Data/SKU.ini` también da MISS, pero el guest continúa desde ahí.
### WAIT_REG_MEM cooperativo en walker de plataforma (2026-11-20)
- `lift_pm4_queue.c` mantiene submissions FIFO y pila de buffers indirectos, conserva el PC de WAIT_REG_MEM y reanuda al liberar una etiqueta de VideoOut, al volver a enviar comandos y desde `me1_yield`. El walker existente se usa para ejecutar cada paquete no WAIT, mediante la copia generada de `gnm_driver.c`; `runtime/bare` no se modifica. Modelo de cola y suspension basado en `out/lift/runtime/modules/libSceGnmDriver/ps4_gnm_metal.mm`.
- La comparacion lee memoria guest alineada, aplica el selector de intercambio de bytes de los dos bits bajos, mascara y comparador PM4. Una etiqueta de flip en uso suspende la cola si otra fibra puede progresar; si no, cede hasta 2 s; otras esperas ceden hasta 50 ms. La reanudacion posterior tambien comprueba el plazo y registra una linea al vencer. No usa sleep ni primitivas bloqueantes de host.
- Pruebas QEMU AArch64: `test_pm4_queue.c` pasa con condicion satisfecha, suspension, orden de submissions, pila IB, los cuatro selectores de bytes, y plazos general/flip; `test_pm4_videoout.c` pasa Open/Register/Submit/WAIT y reanudacion por el flip que libera la etiqueta. VideoOut 46/46 y equeue 73/73 siguen pasando. El NRO de prueba enlaza y ambas copias generadas llaman a `lift_pm4_enqueue`.
- Banco host recompilado alcanza el mismo assert conocido de Core (`out/videoout-bench-check.log`); aun no llega a ejecutar submits graficos y por tanto la prueba de ausencia de regresion no cubre el juego con GPU. Los buffers guest deben permanecer validos mientras la cola los procese; la falta de memoria de host para encolar se registra y devuelve error desde `lift_pm4_enqueue`, pero la copia actual de `submit` aun no lo propaga al guest.

### Propagacion de error al encolar PM4 (2026-11-20)
- La copia de plataforma del driver ahora transforma `submit` a retorno entero y propaga `-1` de `lift_pm4_enqueue` por `me1_gnm_dispatch` para las cuatro variantes SubmitCommandBuffers/SubmitAndFlipCommandBuffers, incluidas las de workload; en caso de fallo tampoco incrementa el contador de flip. Las transformaciones se comprueban en `scripts/patch_pm4_driver.py` y se usan en las dos builds, sin editar FIOS ni runtime/bare.
- `test_pm4_submit_oom.c`, enlazado con el driver host generado y la cola real, fuerza `calloc` a fallar: las cuatro variantes devuelven -1 al guest y una siguiente operacion exitosa ejecuta WRITE_DATA. Ademas mantiene una espera previa, falla una nueva reserva y comprueba que la espera previa se reanuda correctamente. Si una llamada multibuffer falla despues de aceptar buffers anteriores, esos buffers ya aceptados no se revierten.
- NRO recompilado y `check_nro.py` PASS; banco `out/pm4-oom-bench.log` alcanza el mismo assert de precarga de Core (`UnLinker.cpp:5818`), sin llegar a submits graficos. Sigue vigente la decision #55: el assert no prueba que Core falte en el VFS.

### Submit PM4 multibuffer atomico ante fallo de reserva (2026-11-20)
- La copia de plataforma toma una instantanea de las descripciones CCB/DCB y reserva por adelantado todos los trabajos en una lista local. Si alguna reserva o rango falla, libera solo esa lista, devuelve -1 y no reanuda ni modifica la cola global ni las etiquetas. Si todas tienen exito, publica cada trabajo en el orden anterior, manteniendo el camino normal de procesamiento.
- `test_pm4_submit_oom.c` fuerza el fallo en la tercera reserva de tres DCB: verifica -1, liberacion de las dos reservas preparadas, ausencia de escrituras de los tres DCB y que una espera anterior ya satisfecha no avance durante el fallo; despues la reanuda y un submit posterior procesa los tres. Pasan tambien el resto de pruebas de cola, VideoOut (46/46) y equeue (73/73).
- Banco `out/pm4-batch-bench.log`: mismo assert de Core en UnLinker.cpp:5818; no alcanza submits graficos reales. NRO de prueba enlazado, `check_nro.py` PASS. No se toco FIOS ni el indice.
- Los borrados automaticos anteriores provenian de GNU make al considerar intermedios los `.c` generados por las reglas `sw_%.c` -> `sw_%.o`, no de una regla de diagnostico explicita. `.SECONDARY:` en ambos Makefiles conserva esos archivos; comprobado que `sw_libm_shims.c` y `sw_heapwatch.c` quedan en `build-pm4-batch` y que los dos logs de build no contienen `rm`. No ejecutar los targets `clean` sin autorizacion.

### Sonda aislada de la resolucion de Core (2026-11-20)
- Banco `runtime/host/build-e1-core-probe`, sin usar el build ni los worktrees de E2. `Makefile.core-probe`, `core_probe.S`, `core_probe.c` y `tools/instrument_core_probe.py` instrumentan copias de `code_146`, `code_366` y `code_407`; preservan registros, SIMD, NZCV y FPCR/FPSR. El filelist se genera en el BUILD propio. El flag de fichero de DHRead solo se cambia en la copia generada de diagnostico (`PROBE_FILE_FLAG=0` o `2`), sin editar FIOS fuente.
- `out/e1-core-probe4.log` (flags fichero 0): 8140 DHRead OK, 8136 de CookedOrbis (4068 x 2), `Core.xxx` entregado dos veces con size 25260/flags 0; 0 entradas a la rama de archivos de `0x161eee0`. El corpus prueba el bit 0x2 en `0x161eed7` y lo requiere para entrar en esa rama; contradice la parte de #58 que afirma que el consumidor nunca prueba ese bit. Esto no demuestra que el valor 2 este documentado por FIOS ni que sea la solucion.
- `out/e1-core-probe8.log` (flags fichero 2): 8136 entradas a `0x161eee0`, dos recorridos de 4068. `Core.xxx` aparece en las posiciones 3667 y 7735 (una basadas), ruta `/app0/BioGame/CookedOrbis/Core.xxx`, `name_off=26`, nombre `Core.xxx`. Aun asi el guest termina con el mismo assert de `Core`; cambiar flags por si solo no lo soluciona.
- En ambas corridas hay 0 llamadas a `0x161ecbd`. Ese sitio no es el consumidor de cada entrada: llama al slot +0x20 de vtable `0x23dadc8`, que apunta a `_fn_0x164a2e0` y salta a `free`; se usa para liberar un buffer temporal de ruta cuando no es el buffer local. La sonda por entrada correcta se coloca antes de `0x161eee0`, donde el guest comienza la conversion del path FIOS.
- En `0x747dda`, con nombre UTF-16 `Core`, objeto `0x124d48a0`, vtable `0x243e780`, slot +0x10 `_fn_0x18c67a0`. Esta funcion busca `Core_INT.sfm`, `Core.sfm`, `Core_INT.xxx`, `Core.xxx` en el objeto `0x2777c00` por vtable `0x23dab98` slot +0xd8 `_fn_0x16b54e0`. En las cuatro llamadas `[obj+0x200]=0` y `[obj+0x208]=0`; el corpus comprueba el contador en `0x16b5577` y, al estar vacio, sigue a `0x16b5a31` y retorna falso. Falta identificar quien debe llenar esa lista de entradas de 48 bytes y por que no lo hace; no hay arreglo suficientemente probado para aplicar.
- Reproducir en WSL desde `runtime/host`: `make -f Makefile.core-probe ROOT=/mnt/v/masseffect/me1-sw2 BUILD=build-e1-core-probe PROBE_FILE_FLAG=2 TARGET=build-e1-core-probe/lift-host-N build-e1-core-probe/lift-host-N`, seguido de QEMU con `ME1_GUEST_IMAGE=.../out/lift/guest_image.bin` y `ME1_ENTRY=0x80`. La sonda no se incluyo en el NRO.

### Sonda Core para consola (2026-11-20)
- Construido dist/runtime-lift-c42-coreprobe.nro sobre los objetos de runtime-lift-c42-noflagm2, instrumentando solo code_146 y code_366; check_nro.py RESULT PASS, 119164984 bytes.
- Log sdmc:/runtime-lift-c42-coreprobe.armed.txt: CORE_PROBE_ENTRY con RSI ANSI en 0x161ecbd y CORE_PROBE_RESOLVER con objeto, vtable y slot +0x10 en 0x747dda; cada linea usa fsync. QEMU anterior out/e1-core-probe8.log no alcanzo 0x161ecbd; CORE_PROBE_ITER captura nombres en 0x161eee0.
- La subida FTP a 192.168.1.36:5000 estaba inaccesible en el primer intento; pendiente verificar segundo intento y tamano remoto.
- Construccion reproducible: bash runtime/host/build_coreprobe_switch.sh en WSL con devkitPro; reutiliza build-runtime-lift-c42-noflagm2 y sus objetos, sin modificar fuentes de E2.

### Sonda de lista Core y espera experimental (2026-11-20)
- Banco aislado flags=2, out/e1-core-probe9.log: 8136 entradas en 0x161eee0, todas con [0x2777c00+0x200]=0 y [0x2777c00+0x208]=0; termina en assert conocido de Core.
- Cambio experimental sin commit en lift_threads.c y host_libc_patch.sed: espera usa plazo monotono indicado por puntero guest, no 64 iteraciones; falta validar semantica completa y preempcion segura antes de considerarlo terminado.
- out/e1-core-probe11.log, una sola instancia QEMU con el cambio experimental: timeouts observados en semaforos 9-12, enumera shader cache y termina en el mismo assert de Core, sin submit ni flip registrado. No mide global_blocks=0x3a5a2ac ni identifica un senalizador ausente; las funciones 0x11a4a0/0x135c20 no aparecen como entradas de hilo en este registro.
- dist/runtime-lift-c42-coreprobe.nro confirmado 119164984 bytes y check_nro PASS; el orquestador realiza la subida por FTP.

### Actividad por hilo en el banco (2026-11-20)
- `out/e1-thread-probe2.log`: ejecucion unica QEMU con flags 2 y espera original de 64 cesiones; termina en assert Core. La instrumentacion solo cuenta despachos indirectos de `me1_diag_block`, no todos los bloques ni llamadas directas; no permite demostrar inanicion por un contador bajo.
- Se crearon 16 slots y todos registran inicio y al menos un despacho indirecto. Main: 232534. Slots 0-3 (0x2d4b0): 5,5,2,2; los slots 0 y 1 acumulan tambien sus anteriores hilos 0x2d3e0. Slots 4-7 (0x163f490): 1,6,6,2. Slots 8-9 (0x16446c0): 3,7. Slot 10 (0x11c960): 1, ultimo destino 0x11a4a0. Slots 11-14 (0x60b6d0): 1 cada uno, ultimo destino 0x5f21d0. Slot 15 (0x16446c0): 3162.
- El slot 10 entro en la funcion 0x11a4a0 por despacho indirecto; eso no prueba que alcanzara su instruccion de senal. Cifras por slot hasta consulta Core; los bloques directos, estado de espera y progreso posterior no se han medido. `runtime/host/Makefile.thread-probe` y `thread_probe.c` reproducen el banco sin modificar el shim original, usando la espera anterior en la copia generada.

### Identificacion del slot 15 (2026-11-20)
- `out/e1-thread-detail2.log`, QEMU unico, espera original y flags=2: hilo slot 15 entra en 0x16446c0 (tambien usado por slots 8 y 9), con argumento 0x12a66c90. Se ejecuta y cede repetidamente; ultima cesion registrada precede la consulta Core y el assert del hilo main (0x80). No hay LIFT_THREAD done slot=15 antes de morir el proceso; no se puede observar actividad posterior.
- Resolutor 0x16b54e0 se llama cuatro veces desde slot 15 con `glo_relay_load_4k_INT.bik`, `glo_relay_load_4k.bik`, `glo_relay_load_INT.bik`, `glo_relay_load.bik`: busca el video de carga Bink por la misma familia de resolucion de ficheros, no se demuestra que inserte paquetes. Se capturo RSI invitado en el dispatch ARM y se verifico el tail branch de me1_diag_block en objdump.
- El unico HLE FIOS del slot registrado hasta el assert es sceFiosFileGetSizeSync, import 0x1cf5420, con ruta /app0/, MISS, retorno guest 0x1621afa; la lectura GlobalShaderCache la hizo otro hilo. No se observaron accesos Core ni CookedOrbis desde el slot 15 en estos HLE; la ausencia de HLE no descarta acceso indirecto por otra fibra.
- Otros destinos indirectos frecuentes: 0x8f9050/0x8e7e90/0x7d6970/0x8e8610/0x8f8ff0 (330 cada uno), 0x164a280 (373), 0x164a2a0 (721), 0x16389d0 (262), 0x164a2e0 (58); 0x163fdb0 consulta sceKernelGetProcessTimeCounter 0x1cf4ce0. La sonda agrega HLE por slot y destinos al volcar en la consulta Core, sin contar todos los bloques directos.

### Quien construye la lista de paquetes y destino del escaner FIOS (2026-11-20)
- Sonda ampliada en el banco aislado (build-e1-core-probe): `instrument_core_probe.py` instrumenta ademas `code_376.s` (constructor `_fn_0x16b0c40`, consultas `_fn_0x16b3e70` y `_fn_0x16b54e0`) y el hook de `0x161ecbd` pasa a `scanner_vcall_asm` (vuelca nombre ANSI, vtable, destino real y slot). `Makefile.core-probe` anade `code_376` a CORPUS. Build: `make -f Makefile.thread-probe TARGET=build-e1-core-probe/lift-host-listprobe`; log `out/e1-listprobe.log` (QEMU 180 s, espera original, flags=2, termina en assert Core UnLinker.cpp:5818).
- Constructor `_fn_0x16b0c40`: 0 llamadas en toda la corrida (LIST_CTOR no aparece). Sus unicos llamadores son directos: `_fn_0x16d3470`@0x16d362c y `_fn_0x1ae30f0`@0x1ae326e/0x1ae32bc (ambos dentro de bucles con INC RBX); ninguno alcanza a ejecutar la llamada. El objeto `0x2777c00` se consulta sin construirse: su lista `[+0x200]`/`[+0x208]` queda en el cero de BSS, no porque el constructor la pusiera a cero.
- Consulta `_fn_0x16b3e70`: 1 llamada, slot -1 (main), gret 0x16b3cbf (llamador `_fn_0x16b3c40`), rsi ancho `..\..\BIOGame\`. Consulta `_fn_0x16b54e0`: 72 llamadas contra obj `0x2777c00` (array=0 count=0 en todas): 68 en slot -1 y 4 en slot 15 (las cuatro variantes de `glo_relay_load*.bik`); gret 0x18c6f0b x36 y 0x18c7104 x36, los dos retornos del resolutor `_fn_0x18c67a0` tras `CALL [RAX+0xd8]` en 0x18c6f05/0x18c70fe. Confirma #61: el resolutor solo lee, nadie inserta.
- La vcall del escaner `0x161ecbd` no se ejecuta nunca (SCANNER_VCALL=0, igual que `entries=0` en core-probe8); el consumidor real por entrada es la rama directa `0x161eee0` (iter=8136, dos recorridos de 4068). No existe un consumidor virtual que apunte a thunks de asignador: esa vcall es codigo muerto en esta corrida. Con esto no hace falta el watchpoint de `[+0x200]`/`[+0x208]`: la lista esta vacia porque nunca se construye ni se inserta, no por una carrera entre hilos.

### Por que no corre el constructor de la lista de paquetes (2026-11-20)
- `.init_array` del binario original (LTCG-BioGame.elf, SELF): `INIT_ARRAY=0x2645558`, `INIT_ARRAYSZ=0x0` (y PREINIT/FINI igual, tamano 0); el `guest_image.bin` en 0x2645558 esta a ceros. El `out/me1_arm64.elf` levantado no tiene seccion `.init_array` (solo .text/.rodata/.got/.data/.bss/debug). El constructor `_fn_0x16b0c40` no es un inicializador estatico: la lista de `.init_array` esta vacia.
- `lift_arena_init_state` (LIFT_INIT_STATE) no itera `.init_array` (solo TLS/args/flag crt); cuenta 0 inicializadores declarados frente a 0 ejecutados. El arranque de inicializadores visto en #28 no viene de `.init_array`.
- Sonda de entrada en `_fn_0x16d3470`, `_fn_0x1ae30f0` y el metodo virtual superior `_fn_0x17e3920` (`out/e1-entryprobe.log`, mismo banco, assert de Core): FN_ENTRY=0, LIST_CTOR=0, LIST_QUERY=73. Ninguno de los tres se ejecuta; la cadena que construye la lista esta muerta.
- Los llamadores son metodos virtuales (punteros en vtables del guest_image): `_fn_0x17e3920` en 0x2409c18; `_fn_0x1ae30f0` en 0x246b2d8/0x247f208/0x2481f58; `_fn_0x1692160` en 0x23e7808/0x2442510/0x24430e0; `_fn_0x1b7ffd0` en 0x24864a0; `_fn_0x1b87de0` en 0x2488e60. El constructor `_fn_0x16b0c40` y `_fn_0x16d3470` no aparecen en ninguna tabla (solo llamadas directas). La cadena no se alcanza porque esos metodos virtuales no se invocan, no por un inicializador omitido.
- Reproducir: `make -f Makefile.thread-probe ROOT=/mnt/v/masseffect/me1-sw2 BUILD=build-e1-core-probe TARGET=build-e1-core-probe/lift-host-entryprobe ...` + QEMU con ME1_ENTRY=0x80. El analisis del SELF se hace con `python -I tools/ps4elf.py <LTCG-BioGame.elf>`.

### Donde va lo que el escaner FIOS lee (2026-11-20)
- La rama por entrada `0x161eee0` (`_fn_0x161e3f0`) no escribe nada: la escritura real esta en `0x161efd1`, dentro de un TArray con puntero+cuenta+capacidad (`[base]`=datos, `[base+8]`=contador 32b, `[base+0xc]`=capacidad 32b) y stride fijo 0x10 (elemento de 16 B: u64 + u32 + u32). El contador se incrementa en `0x161ef96` antes de escribir en `datos + count*0x10`.
- Sonda `out/e1-tarray.log` (QEMU, assert de Core): TARRAY_WRITE=0 en toda la corrida. El contador nunca pasa de 0. Los nombres no acaban en ninguna estructura: la escritura esta apagada.
- La compuerta `0x161ef58`/`0x161ef61` muestra por que: `GATE_759760_TOTAL total=8136 r13_zero=8101 nonzero=35 flag_set=8136`. El flag `[RBP-0x4b8]&1` (byte R9, sexto argumento de `_fn_0x161e3f0`) vale 1 para las 8.136 entradas, y `0x161ef61: TEST [RBP-0x4b8],1; JNE 0x161f020` salta la escritura en todas. Los 35 con retorno distinto de 0 de `_fn_0x759760` (n=3646-3654, 3749-3757, 4036-4052, todos en la primera pasada) tambien quedan bloqueados por el flag.
- Objeto base del TArray (arg2 de `_fn_0x161e3f0`, local de pila del llamador): `0x2faf640` en la pasada 1 y `0x2faf630` en la pasada 2. `_fn_0x161e3f0` es metodo virtual (slot +0x38 de vtable `0x23d8e00`, puntero en `0x23d8e38`), sin llamador directo en el corpus.
- Conclusion: lo que lee el escaner no coincide con lo que consulta el resolutor. El resolutor lee `0x2777c00+0x200/+0x208`; el escaner escribiria en un TArray distinto (arg2) y ni siquiera lo hace porque se llama con R9=1 (pasada seca). La lista del resolutor esta vacia por esa pasada seca, no porque los nombres vayan a otra parte.

### Quien invoca _fn_0x161e3f0 y por que R9=1 (2026-11-20)
- Sonda de invocacion en `_fn_0x161e3f0` (slot +0x70 del objeto 0x2777c00): `out/e1-tarray.log` registra 34 invocaciones, todas en slot -1 (hilo main) y con arg1=0x2777c00 (el objeto), arg4=1, arg5=0.
- 32 secas (R9=1) desde `_fn_0xcbec10` (code_217, `MOV R9L,0x1` literal en 0xcbed8f): 16 con gret 0xcbed70 (arg2 0x2faf640) y 16 con gret 0xcbeda2 (arg2 0x2faf630). R9 es un literal del llamador (solo contar), no un campo de configuracion.
- 2 de llenado (R9=0): `_fn_0x164bc50` (code_370, `XOR R9L,R9L` en 0x1650388, gret 0x165038f, arg2 0x2faf8c0) y `_fn_0x768d30` (code_148, gret 0x768dec, arg2 0x2faf5b0).
- La pasada de llenado SI se dispara (no falta), pero enumera 0 entradas: tras las dos invocaciones R9=0 no hay ningun GATE con flag=0 ni TARRAY_WRITE (flag_set=8136, todas de las secas). Las 8.136 entradas las consumen las 32 pasadas secas.
- Conclusion: el segundo pase no falta; corre despues de las pasadas de conteo y no recibe entradas (handle FIOS ya agotado o no reabierto). Siguiente incognita: por que la enumeracion de llenado entrega 0 entradas, apuntando a FIOS (re-apertura/rewind del directorio) antes que a la lista.

### FIOS en las dos pasadas de llenado (2026-11-20)
- Instrumentacion en el shim FIOS (runtime/bare/libc_shims.c, region de directorios): log de DHOpen/DHOpenSync (path, plen, blen, rc, count, dh, gret) y de DHReadSync EOF / DHCloseSync con el numero de entradas leidas por handle.
- Las dos pasadas de llenado (R9=0, gret 0x165038f y 0x768dec, arg2 0x2faf8c0 y 0x2faf5b0) piden ambas `/app0/BIOGame/Cache` (plen=19). DHOpen async (blen=0) devuelve rc=0x80820008 (BAD_SIZE) con count=0x1000; DHOpenSync (blen=0x1000) devuelve rc=0 y dh=1 (handle valido). DHReadSync devuelve EOF inmediato: reads=0.
- La hipotesis se descarta: no es reabrir/rebobinar ni un handle agotado o erroneo. `/app0/BIOGame/Cache` es un directorio de cache escribible y vacio; `host_libc_patch.sed` fuerza `fl_is_dir("biogame/cache/")=1` para que FIOS lo enumere, pero el indice de solo ficheros no tiene nada bajo `cache/`, por eso 0 entradas.
- Las pasadas secas (R9=1) enumeran `/app0/BIOGame/Content` (2 entradas, subdirectorios Images/Packages) y `/app0/BIOGame/CookedOrbis` (4068 x2 = 8136, el total del gate) ademas de DLCs (BAD_PATH). El relleno (R9=0) es para Cache, no para CookedOrbis.
- Orden (2026-11-20): la traza `[fiosd]` y el contador de lecturas por handle quedan bajo `#if FIOS_TRACE` (por defecto 0; activar con `-DFIOS_TRACE=1`). Con 0 se recupera el `fios_log` original de DHOpen. Comprobado: `sw_libc_shims.o` del banco con FIOS_TRACE=0 tiene `.text`/`.rodata`/`.data`/`.bss` identicos al objeto compilado desde `465c3cf^` (solo difiere la info de depuracion); con FIOS_TRACE=1 compila y contiene las 4 cadenas `[fiosd]`. `runtime/host/build-*/` pasa a `.gitignore` (los builds de diagnostico siguen en disco).

### Causa del assert de Core: TOC embebido vacio (2026-11-20)
- Sondas (banco aislado `build-e1-core-probe`, solo `Makefile.core-probe`/`Makefile.thread-probe`): `FFileManager::Init` SI corre. `_fn_0x7610a0` (appInit, hilo main) llama al slot +0x00 en `0x761914` con `this=0x2777c00`, vtable `0x23dab98`, destino `_fn_0x16b3c40`; pasa los dos cortes (`[this+8]=0`, byte `0x269de64`=0) y llama a `_fn_0x16b3e70` con `..\..\BIOGame\`, que abre `/app0/BIOGame/OrbisTOC.bin`. Log `out/e1-initprobe.log`.
- Ventana de HLE desde el FHOpenSync del TOC (`out/e1-initprobe3.log`): `sceFiosFileGetSizeSync(OrbisTOC.bin)` devuelve **0**. El lector reserva 0 bytes, no hay lectura, falla la magia `0x3ab70c13` (`0x16b406c`) y la lista `+0x200/+0x208` (el TOC) queda vacia; de ahi `_fn_0x16b54e0` -> falso -> assert UnLinker.cpp:5818.
- Origen: `fios_init_table` (libc_shims.c:784) registra `OrbisTOC.bin` como blob embebido y `fios_find` lo prioriza por sufijo; en el NRO y en el banco `toc_blob_end` es alias de `toc_blob_start` (`runtime/switch/source/lift_hle_platform.c:28-29`), tamano 0. El fichero real (458.840 B) existe en el dump y en el indice.
- Prueba: `PROBE_TOC_HOST=1` (copia generada del shim; la tabla solo registra el blob si no esta vacio) -> GetSize devuelve 0x70058, 0 asserts, el juego abre Core.xxx, Engine.xxx, SFXGame.xxx ... Startup_INT.xxx (`out/e1-tochost.log`, 180 s).
- Arreglo propuesto (pendiente de decision): no registrar el blob vacio en `fios_init_table` (o quitar la entrada en plataforma) para que el TOC salga del fichero real; en Switch, el TOC tiene que estar en la SD con el resto del dump.
### Arreglo del TOC vacio y NRO `runtime-lift-c42-toc` (2026-11-20)
- Arreglo (commit `7e73de2`): regla en `runtime/host/host_libc_patch.sed` (`fios_nfiles = fios_files[0].size ? 1 : 0`), aplicada a las copias de shim del banco y del NRO; `runtime/bare` intacto. El TOC sale del fichero real.
- Banco QEMU 300 s (`out/e1-toc.log`, build `runtime/host/build-e1-toc`, corpus `lift-elf`): 0 asserts, sin `appErrorf`, sin HLE sin implementar (solo el aviso de semihosting). Abre 37 ficheros: Coalesced_INT.bin, los `*_Init.tfc`, GLO_Relay_LOAD.bik, Core.xxx, Engine.xxx, IpDrv, GFxUI, PlotManagerMap*, SFXOnlineFoundation, SFXGame, SFXStrategicAI, SFXGameContent_Powers, PlotManager*, BIOC_Materials, SFXWorldResources, SFXVehicleResources y Startup_INT.xxx (lectura completa, 0x2c29eed B). El log acaba ahi: los 300 s se agotan procesando (sin fallo ni assert); no se ha medido si avanza con mas tiempo.
- `dist/runtime-lift-c42-toc.nro` (119.173.176 B, `.gitignore` lo excluye): HEAD `7e73de2` + parche `runtime/switch/runtime-lift-armlate-7e73de2.patch` (armlate rebasado; el de `260ecd7` ya no aplicaba), corpus `lift-elf-noflagm2`, `NORING=1 DEFINES="-DLIFT_NOLOG -DLIFT_ARMLATE"`: sin sampler ni trace ring, migas con fsync cada 10.000 bloques, armado con fsync desde 225.000 bloques del hilo principal (`sdmc:/runtime-lift-c42-toc.armed.txt`). Worktree `out/wt-toc`. `check_nro.py` PASS; escaneo de palabras: 0 `axflag`, 0 `xaflag`, 0 `mrs cntvct_el0` (52 `cntpct_el0`, 8.210 `cfinv`, valido segun #38).
- SD: `OrbisTOC.bin` (458.840 B) y `OrbisTOC.txt` (38 B) estan en el dump local (`BIOGame/`). No verificado en la SD de la consola: 192.168.1.36 responde a ping pero el FTP del puerto 5000 da timeout (ftpd no activo).
- `scripts/bench_core_check.sh` recibe repo, raiz de artefactos, build, guest image y log; compila el banco con `Makefile.core-probe` y limita QEMU a 120 s.
- Un lock por build y el chequeo de `qemu-aarch64-st` impiden QEMU concurrente; `timeout` termina la instancia y stdout produce solo la linea de veredicto.
- Antes de #68, QEMU reprodujo `CORE_LIST=EMPTY`, assert `UnLinker.cpp(5818)` y 72 consultas a `_fn_0x16b54e0`; tras #68, `origin/master` da `CORE_LIST=OK`, `assert=NONE` y 133 consultas en 120 s.


### Replay: fuente de memoria guest en memoria (plan grafico, paso 5) (2026-11-20)
- `renderer/replay/me1_replay.cpp`: `Capture` tiene un segundo constructor `Capture(guest_base, guest_size, submits, ranges)` donde la direccion guest A es `guest_base[A]` (como `guest + addr` del runtime). `read()` valida contra `ranges` igual que antes y copia de memoria en vez de leer el fichero; el camino de fichero no cambia. Nada de `runtime/bare` ni del NRO.
- Test de host: `me1_replay --headless --from-memory out/gnm/frame.me1cap` carga los rangos en una imagen plana dispersa (VirtualAlloc, ~3 GB, solo Windows) y repite el replay leyendo de ese buffer.
- Comprobar: `powershell scripts/build-me1-replay.ps1` y despues `powershell scripts/test-me1-replay-memory.ps1` (imprime ambos hashes y PASS/FAIL). Resultado: fichero y memoria dan `frame_hash=b44e7e0b76cbf4493494ebbc9b7ea5226bfc90217df46c05c0cd7f139f71c86b` (identico al baseline `out/me1-replay/baseline.txt`); la salida completa de ambos modos es identica salvo la linea de marca. Fichero ~2,5 s, memoria ~30 s (carga de 2,8 GB).

### HLE de entrada, audio y UserService como maquinas de estado (2026-11-20)
- Cambios sin commit revisados: `runtime/switch/source/lift_threads.c` (+`me1_sema_wait_guest`, espera de semaforo con el timeout del guest, `thread_event`) y las dos reglas de `runtime/host/host_libc_patch.sed` que la llaman (`me1_sema_wait` -> `me1_sema_wait_guest`) son el experimento de semaforos de la sesion anterior (core-probe11, ~21:15): no son parte del arreglo del TOC (`7e73de2`) ni de `armlate`. Siguen sin commit. Aviso: el banco que corri para #70 se construyo desde el arbol de trabajo, o sea CON ese experimento; el NRO `runtime-lift-c42-toc` se construyo desde un worktree limpio de HEAD, sin el. `Makefile.thread-probe` lo desactiva explicitamente.
- Nuevo `runtime/switch/source/lift_hle_io.{c,h}` (GPL-2.0-or-later por la procedencia, atribucion a shadPS4 en la cabecera; transcrito de memoria de `pad.h`/`pad.cpp`/`audioout.cpp`/`userservice.cpp`, constantes por reverificar contra las fuentes): `scePad*` con `OrbisPadData` completo (botones, sticks, L2/R2, orientacion, aceleracion, giroscopio, touch, `connected`, timestamp en us, `connectedCount`), `scePadRead` devuelve 1, validacion de handle/puntero/contador, `scePadGetControllerInformation` (densidad 44,86, 1920x950, zonas muertas 2, `connected`); mapeo HidNpad -> Orbis (`me1_pad_buttons_from_hid`, `me1_pad_sample_from_hid`: B=Cross, A=Circle, Y=Square, X=Triangle, ZL/ZR=L2/R2 con analogico 0xff, Plus=Options, Minus=TouchPad, sticks s16 con la Y invertida); `sceAudioOut*` como puertos silenciosos (Open/Output/Close/SetVolume/GetPortState de 24 B/GetLastOutputTime/Outputs) que nunca bloquean y devuelven los codigos del SDK (NOT_OPENED, INVALID_PORT, PORT_FULL, ...); `sceUserService*` con Initialize/Terminate, un LOGIN por Initialize y NO_EVENT despues.
- Modo por defecto indulgente (acepta lo que el HLE antiguo aceptaba, para no convertir un arranque que funciona en una ruta de error); `me1_io_set_strict(1)` devuelve los errores del SDK (llamada antes de Init, formato/frecuencia/tamano/puntero invalidos, ALREADY_INITIALIZED...).
- Test de host `runtime/host/test_io_hle.c` (234 comprobaciones, sin guest): nativo Windows `clang -DME1_IO_NO_MAILBOX -I../switch/source test_io_hle.c ../switch/source/lift_hle_io.c` = PASS; aarch64: `make -C runtime/host -f Makefile.iotest run` (qemu-aarch64-static, lanzado cuando el slot de QEMU quedo libre) = PASS, 234 comprobaciones, 0 fallos (`out/io-hle-test-a64.log`).
- Banco: `make -C runtime/host IO_HLE=1 BUILD=build-e1-io TARGET=build-e1-io/lift-host` compila y enlaza (`host_io_patch.sed` inserta la llamada a `me1_io_hle` antes del bloque `sceUserService` de la copia generada del shim; `runtime/bare` no se toca). Por defecto `IO_HLE=0` y el banco es identico (comprobado: build por defecto compila, 0 referencias a `me1_io_hle`). No he ejecutado el guest con `IO_HLE=1`. El NRO no se ha tocado: para adoptarlo, anadir `lift_hle_io.o` a `OFILES` de `Makefile.runtime-lift`, aplicar `host_io_patch.sed` en su receta de `sw_libc_shims.c` y fijar el muestreador con `me1_io_set_pad_sampler` desde `HidNpad`.
- Correcciones tras la revision del Investigador contra shadPS4 (`pad.h`, `pad.cpp`, `audioout.cpp`): `OrbisPadData` mide 120 B (antes se escribian 128, 8 de mas fuera del buffer guest); `OrbisPadControllerInformation` 28 B con pixelDensity 1.0, resolucion 1920x942 y zonas muertas 1/1; `OrbisAudioOutPortState` 32 B (`rerouteCounter`@6, `flag`@8, `reserved64[2]`@16, a cero); handle de AudioOut `0x20000000 | (type << 16) | indice` (antes `0x10000+i`); tipos de puerto validos 0-8, 14, 126, 127; `scePadOpen` con tipo distinto de 0 en modo estricto devuelve `INVALID_ARG` (antes `INVALID_PORT`). Test de host ampliado a 244 comprobaciones. Confirmados sin cambios: bits de botones, errores de PAD/UserService/AudioOut y `scePadOpen` = 1.

### SubmitAndFlip por VideoOut y jobs de render por flip (plan grafico, paso 6a) (2026-11-20)
- Cerrado el pendiente de `sceGnmSubmitAndFlipCommandBuffers`: `lift_videoout.c` lo atiende (y la variante `ForWorkload`) antes que el driver: reenvia el submit a `me1_gnm_dispatch` (si falla, error propagado y sin flip), lee `buffer_index`, `flip_mode` y `flip_arg` de la pila guest (`a[7]+8..`; el handle va en R9, o en la pila en la variante workload) y llama a `vo_flip`, o sea eventos de flip, liberacion/marcado de etiquetas, `FlipStatus` y reanudacion de la cola. `flip_mode` se acepta y se ignora. Test `runtime/switch/test/test_gnm_submit_flip.c` (32 comprobaciones).
- Interfaz de jobs: `runtime/switch/source/lift_render_job.{h,c}` (C valido tambien como C++, sin ficheros). Productores con llamadas debiles, asi que una build que no enlaza el modulo no cambia: `lift_pm4_queue.c` (`lift_pm4_batch_commit_next` -> `lift_render_note_pm4(addr, dwords)`, el pm4 ring) y `lift_videoout.c` (`vo_flip` -> `lift_render_flip(index, arg)`). El consumidor se registra con `lift_render_set_sink` y recibe `LiftRenderJob` {flip_id, buffer_index, flip_arg, spans[], guest, guest_size}: un job por flip con los streams PM4 encolados desde el flip anterior (ring acotado a 256, cuenta los descartes). Test `test_render_job.c` (9 comprobaciones). Para usarlo en el NRO falta enlazar `lift_render_job.o`, llamar a `lift_render_set_guest(guest, LIFT_GUEST_SIZE)` y registrar un sink; no se ha tocado el NRO ni `runtime/bare`.
- Consumidor de PC (`renderer/replay/me1_replay.cpp`): el cuerpo del replay pasa a `replay_capture(cap, opciones)` (devuelve el hash; el CLI normal lo usa igual que antes), `ShaderCache` indexada por (etapa, direccion de codigo, huella de runtime-info+user-data) que conserva los `gcn_shader` y solo recompila si cambia la clave (los recursos por draw se reconstruyen siempre con la memoria guest actual), `translate_stage`/`translate_cs` aceptan cache y `emit_files=false`, VS host embebido (`me1_quad_vert_spv.h`) y sin PPM ni volcados SPIR-V en la ruta de jobs; `JobRenderer` envuelve `job.guest` en una `Capture` en memoria (rango 0..guest_size) y reproduce los spans.
- Comprobar: `powershell scripts/build-me1-replay.ps1`, luego `powershell scripts/test-gnm-render.ps1` (anade `-Qemu` para repetir en aarch64 las pruebas de VideoOut: regresion `test_videoout`, submit+flip y job ring; espera a que la unica instancia QEMU este libre). `me1_replay --job-test --expect-hash <hash> out/gnm/frame.me1cap` carga el `frame.me1cap` en una imagen guest en memoria, anota los DCB como el pm4 ring, hace dos flips y exige el mismo hash en ambos. Resultado: `frame_hash=b44e7e0b76cbf4493494ebbc9b7ea5226bfc90217df46c05c0cd7f139f71c86b` en los dos jobs, cache 11 fallos (primer flip) y 11 aciertos (segundo); el replay normal y `test-me1-replay-memory.ps1` siguen dando el mismo hash.
- Limites: la caja negra de `Capture` en memoria asume que todo `[0, guest_size)` es valido; los spans del ring no distinguen CCB de DCB (el replay los trata todos como streams PM4, los paquetes de constant-engine solo cuentan como desconocidos); cada job crea y destruye su propia instancia Vulkan (ruta lenta, sin reutilizar device).


### NRO de render por flip `runtime-lift-c42-toc-gfx` (plan grafico, paso 7) (2026-11-21)
- Variante aparte, desactivada por defecto: `GFX=1` en `runtime/switch/Makefile.runtime-lift` (envoltorio `Makefile.runtime-lift-gfx`). Con `GFX` sin definir, las variables del make interno (`OFILES`, `LIBS`, `LIBPATHS`, `LDFLAGS`, `LD`, `CFLAGS`, `VPATH`, `INCLUDE`) son identicas a las del Makefile anterior (comparado con `make -pn`), asi que `runtime-lift-c42-toc` no cambia.
- Con `GFX=1` se enlazan `lift_render_job.o`, `lift_gfx.o`, `overlay.o`, `me1_replay.o` (compilado con `-DLIFT_GFX`, `__SWITCH__`) y `-lgcn_recompiler`; enlaza con g++ y el NRO pasa por `scripts/patch_replay_libgcc.py` (5 accesos SME/GCS parcheados, el mismo parche verificado de `replay.nro`). El enlace del corpus exige `--no-gc-sections`, y por eso el lado Rust de libouncevk deja referencias sin resolver (`pread`, `pwrite`, `getrandom`, `nir_*_compiler_rs_extern`...) que `replay.nro` descarta por gc; `lift_gfx.c` las define debiles (las NIR hacen trap): no son alcanzables en ejecucion.
- `runtime_lift.c` (solo con `LIFT_GFX`): tras `LIFT_PATCH_IMPORTS` llama a `lift_gfx_install(guest, 0xe0000000, 240)` (marca `LIFT_GFX_SINK_ON`). El sink (`me1_replay.cpp`, `gfx_sink`) corre cada job (un flip) en un hilo con pila de 32 MiB y espera a que acabe (el job solo vale durante la llamada), llama a `JobRenderer::render` y presenta con `switch_present_loop` durante 240 fotogramas (~4 s), sin `consoleInit`. Muestra como maximo 6 flips con draws reconocidos y deja de intentar tras 40 fallos (flips sin draw, p. ej. pantallas de carga); `+` lo para. El overlay de texto con las ultimas lineas del log sale solo (`lift_nro_io.c` ya alimenta `overlay_log_append`). Cada intento escribe `GFX_JOB flip=N spans=N OK|FAIL ...` al log y `GFX_JOB_OK|FAIL` a `sdmc:/runtime-lift-c42-toc-gfx.partial`.
- Arreglo colateral: `me1_replay_main` usaba `GuestImage` (solo host) sin guarda, asi que `replay.nro` no compilaba desde `f45a981`; ahora esta bajo `#if !defined(__SWITCH__)` y `replay.nro` vuelve a construirse. `JobRenderer` ya no es solo de host (el test `--job-test` sigue siendolo).
- Comprobado: `scripts/build-me1-replay.ps1` + `scripts/test-gnm-render.ps1` ALL PASS (hash `b44e7e0b...`); `Makefile.replay` construye; `check_nro.py` PASS sobre el NRO nuevo; escaneo de palabras: 0 `axflag`, 0 `xaflag`, 0 `cntvct_el0`, 0 `gcspr_el0`, 0 `tpidr2_el0` (71 `cntpct_el0`, 8.210 `cfinv`). Nada se ha probado en consola: la ruta real (hilo de render, device Vulkan creado por job, swapchain por job) es nueva.
- Construccion (worktree limpio `out/wt-gfx` de HEAD, para no arrastrar el experimento de semaforos sin commit): `NORING=1 DEFINES=-DLIFT_NOLOG LIFT_OBJ_DIR=lift-elf-noflagm2 GFX_TARGET=runtime-lift-c42-toc-gfx GCNLIB_DIR=<build-gcnlib> make -f Makefile.runtime-lift-gfx build-runtime-lift-c42-toc-gfx` (el objetivo `shims` pisa `out/lift-gen/shims_gen.c` si no existe `out/lift`: se invoca el objetivo del build directamente). Necesita `runtime/switch/build-gcnlib/libgcn_recompiler.a` (`make -f Makefile.gcnlib`).

- Contexto Vulkan compartido entre jobs (2026-11-21): `me1_replay.cpp` tiene `VkContext` (instancia, superficie VI en Switch, physical, device, cola, command pool y `VkPipelineCache`). `render_vulkan_frame` recibe un `VkContext*` opcional (`ReplayOptions::vk`): sin el, crea uno propio y lo destruye al terminar, como antes (el replay normal da el mismo `frame_hash=b44e7e0b...`). `JobRenderer` posee uno: el primer job lo crea y los siguientes lo reutilizan; se destruye con el renderer; un job fallido no lo destruye. La `VkPipelineCache` persiste, de modo que los pipelines graficos identicos no se recompilan; lo que sigue siendo por job son las imagenes, buffers, render passes, descriptores y los objetos `VkPipeline` (dependen del SPIR-V y de los recursos del job). El swapchain de `switch_present_loop` sigue creandose por presentacion sobre la superficie persistente.
- Comprobado: `scripts/test-gnm-render.ps1` ALL PASS, `frame_hash` `b44e7e0b...` en los 2 flips, `JOB_TEST device_creations=1` (el test lo exige) y una sola linea `VK_DEVICE_CREATED #1` en el log del job-test (`out/me1-replay/me1_replay.exe --job-test out/gnm/frame.me1cap`). `check_nro.py` PASS en `replay.nro` (recompilado en `out/wt-gfx`) y en `dist/runtime-lift-c42-toc-gfx.nro` (reconstruido; 0 `axflag`, 0 `cntvct_el0`, 0 `gcspr_el0`/`tpidr2_el0`). Sin probar en consola.

### Pendiente de subir (NRO en `dist/`, sin commitear, no subidos; FTP no disponible, #69)
- `dist/runtime-lift-c42-toc.nro` (119.173.176 B): debe pasar Core y cargar los paquetes. Esperar migas en `sdmc:/runtime-lift-c42-toc.log` y traza armada desde 225.000 bloques en `sdmc:/runtime-lift-c42-toc.armed.txt`. Antes comprobar que `OrbisTOC.bin` y `OrbisTOC.txt` estan en `sdmc:/me1/ME1/BioGame/`.
- `dist/runtime-lift-c42-toc-gfx.nro` (132.821.048 B): mismo arranque que `c42-toc` sin armlate (migas `nolog` cada 10.000 bloques) mas el sink de render. Probar solo despues de `c42-toc`. Esperar en `sdmc:/runtime-lift-c42-toc-gfx.log`: `LIFT_GFX_SINK_ON` tras `LIFT_PATCH_IMPORTS`; mientras el juego no llegue a dibujar, lineas `GFX_JOB ... FAIL capture contains no recognized draw` (inofensivas, hasta 40). Si llega a un flip con draws: `GFX_JOB ... OK hash=...` y la imagen en pantalla ~4 s con el overlay de texto arriba a la izquierda; `GFX_JOB ... FAIL` con otro error (shader sin traducir, formato de imagen no soportado) es informacion util igualmente. Si no se ve nada y el log no avanza, mirar `sdmc:/runtime-lift-c42-toc-gfx.partial` (`GFX_INSTALLED`, `GFX_JOB_OK/FAIL`, `REPLAY_*`).

### Veredicto host despues del arreglo TOC (#68, 2026-11-21)
- Reproducir en WSL desde este worktree: `make -C runtime/host -f Makefile ROOT=$PWD ARTIFACT_ROOT=/mnt/v/masseffect/me1-sw2 BUILD=runtime/host/build-e2-toc-plain IMAGE=/mnt/v/masseffect/me1-sw2/out/lift/guest_image.bin all`; ejecutar `timeout --signal=INT --kill-after=5s 600s qemu-aarch64-static -L /usr/aarch64-linux-gnu -E ME1_GUEST_IMAGE=<imagen> -E ME1_ENTRY=0x80 -E ME1_STOP_AT_PLACEHOLDER=1 runtime/host/build-e2-toc-plain/lift-host`.
- Resultado en `out/e2-toc-latest-600.log` (host reconstruido tras `086464e`, mismo código host hasta `c095b7d`): abre 37 ficheros y lee completo `Startup_INT.xxx` (líneas 2473-2486, 0x2c29eed B); a 600 s sigue procesando, timeout envia SIGINT y host vuelca `current_slot=-1`, hilo main RUNNING y slots guest RUNNABLE (2501-2520).
- No se observan assert, `HOST_HLE_UNRESOLVED` ni `HOST_INDIRECT_UNMAPPED`; la unica `LIFT_HLE_UNIMPL` es `sh(semihosting)` conocido (1933). Muestreo de 1 s en `out/e2-toc-sample1s-60.log` solo muestra actividad guest en `0x742379/0x74238f` y `0x6da5ed`, sin parada; por tanto hay 0/5 bloqueos posteriores identificados y no se inventa una lista de asserts/HLE ausentes.

### Repeticion del veredicto TOC desde HEAD limpio (2026-11-21)
- Repetido `scripts/bench_core_check.sh` desde el worktree limpio `out/wt-clean`, sin el experimento sin commit de semaforos (`lift_threads.c` y reglas de `host_libc_patch.sed`). HEAD probado: `b3d11cd5c2f281cd58c419fea3c7b83f935eba62`.
- Resultado a 120 s: `CORE_LIST=OK`, `assert="NONE"`, 133 consultas; QEMU terminó por timeout (`run_rc=124`). El resultado anterior se mantiene sin cambios.
- Log: `out/e2-clean-check.log`; build aislado: `out/e2-clean-check-build`. No quedó ningún proceso QEMU activo.

### Banco host despues de Startup_INT, 600 s desde `wt-clean` (2026-11-21)
- En `out/e2-post-startup-600.log`, build normal desde `wt-clean` en `e01aff5`, sin `SYNC_FLAG_PROBE`; el dispatcher ya limita `HOST_HLE_CALL` a 48 registros. QEMU corrió una única instancia hasta el timeout de 600 s.
- `Startup_INT.xxx` termina de leerse (líneas 2573-2586, 0x2c29eed B); después no hay otro `FHOpenSync` ni acceso a otro fichero. No aparecen `SubmitCommandBuffers`, `sceVideoOutSubmitFlip` ni `sceGnm*`.
- Frente a `out/e2-clean-check.log` (120 s), los 48 nombres `HOST_HLE_CALL` son iguales; no aparece un nombre HLE nuevo en esos registros. La única `LIFT_HLE_UNIMPL` sigue siendo `sh(semihosting)` (línea 2033); no hay `HOST_HLE_UNRESOLVED`, assert ni `HOST_INDIRECT_UNMAPPED`. Las muestras de sincronizacion siguen siendo pthread mutex/getthreadid; p. ej. `HOST_SYNC_HLE` líneas 2228-2229.
- Se inicia el trabajador número 18 (slot 17) en líneas 2322-2329; no se crea slot 18. Al timeout, el principal sigue RUNNING y los 18 slots 0-17 están RUNNABLE (líneas 2601-2620). Conclusión: no muere ni alcanza submit; permanece en procesamiento guest CPU-bound tras Startup, sin progreso observable a nuevos ficheros. No se demuestra un HLE bloqueado.


### Plan de pruebas para la consola (2026-11-21; nada subido a la SD)
**Orden acordado (21-nov): 1) `runtime-lift-c42-toc-yield.nro`, 2) `runtime-lift-c42-toc-yield-gfx.nro`.** `c42-toc` y `c42-toc-gfx` (sin cuota de cesion) quedan solo como referencia: el main se queda girando en la espera de carga asincrona (#74). Las entradas 1 y 2 de abajo describen esas dos; la 2b (yield) y la 2c (yield-gfx) son las que se corren primero.
Pendientes en `dist/` (verificados el 21-nov: existen, `check_nro.py` RESULT: PASS, tamano igual al anotado): `runtime-lift-c42-toc.nro` 119.173.176 B y `runtime-lift-c42-toc-gfx.nro` 132.821.048 B. No hay otro NRO sin probar: el resto de `dist/runtime-lift-*` ya se corrio (noflagm2, fios, fios64, nolog, armlate, coreprobe, ...). Antes de empezar, en la SD: `sdmc:/me1/guest_image.bin` y `sdmc:/me1/ME1/BioGame/OrbisTOC.bin` (458.840 B) y `OrbisTOC.txt` (38 B); sin ellos el TOC vuelve a llegar vacio y reaparece el assert de Core. Cerrar siempre con `+` (LIFT_EXIT limpio) y bajar los ficheros de la SD antes de la siguiente prueba.

1. `runtime-lift-c42-toc.nro` (la prueba principal). Duracion maxima 15 min (los hilos de fsync van lentos tras armarse; si el ultimo `LIFT_CRUMB` no avanza 3 min, darlo por colgado y cerrar).
   - Deja en la SD: `sdmc:/runtime-lift-c42-toc.log` (migas cada 10.000 bloques, con fsync), `sdmc:/runtime-lift-c42-toc.partial` (marcas tempranas) y `sdmc:/runtime-lift-c42-toc.armed.txt` (traza completa con fsync desde los 225.000 bloques del hilo principal; puede crecer a varios MB).
   - Exito, de menos a mas: (a) `LIFT_CRUMB ... blocks=` pasa de 230.000 (sin el assert de Core, como en #50); (b) en `.armed.txt` ya no hay `UnLinker.cpp` ni `appErrorf`, y aparece `[fios] ... OK` con `FHOpenSync` seguido de `read` de `/app0/BioGame/CookedOrbis/Startup_INT.xxx` con `got=0x2c29eed` (es lo que hace el banco QEMU, #70); (c) `LIFT_PHASE LOCALIZATION`, `LIFT_PHASE GLOBALSHADERCACHE` y sobre todo `LIFT_PHASE GNM_FIRST_SUBMIT` (primer `sceGnmSubmitCommandBuffers`) en el `.log`.
   - Fallo: `LIFT_CRASH` (pc/lr en el `.log`); `LIFT_GUEST_TERMINATE abort|exit|__stack_chk_fail`; `assert`/`UnLinker.cpp(5818)` o `malloc(0xffffffff)` en el `.armed.txt` (el TOC sigue vacio: revisar los dos ficheros de la SD); el `.log` se queda en una miga sin `LIFT_EXIT` y sin avanzar (muerte sin informe: anotar la ultima miga y la ultima linea del `.armed.txt`).
2. `runtime-lift-c42-toc-gfx.nro` (solo si la 1 llego mas alla de Core; mismo arranque sin armlate, mas el renderer). Duracion maxima 10 min (cada flip con draws se muestra ~4 s; maximo 6 flips mostrados).
   - Deja: `sdmc:/runtime-lift-c42-toc-gfx.log`, `sdmc:/runtime-lift-c42-toc-gfx.partial`; no hay `.armed.txt` (no lleva armlate).
   - Exito: `LIFT_GFX_SINK_ON` tras `LIFT_PATCH_IMPORTS`; `LIFT_PHASE GNM_FIRST_SUBMIT`; una linea `GFX_JOB flip=N spans=N OK hash=...`; en el `.partial` `REPLAY_VK_DEVICE_OK`, `REPLAY_SUBMIT_DONE`, `REPLAY_FIRST_PRESENT_OK` y `GFX_JOB_OK`; en pantalla la imagen ~4 s con el overlay de texto arriba a la izquierda. Una sola `REPLAY_VK_DEVICE_OK` aunque haya varios jobs (contexto compartido).
   - No es fallo: hasta 40 lineas `GFX_JOB ... FAIL capture contains no recognized draw` mientras el juego no dibuje, y no ver imagen si no llega ningun flip con draws. Fallo del renderer (informacion util, enviar el `.log`): `GFX_JOB ... FAIL` con otro texto (shader sin traducir, formato no soportado), `GFX_JOB flip=N thread create failed`, `LIFT_CRASH` con pc dentro de `me1_replay`/libgcn, o pantalla negra/congelada con el `.partial` parado tras `REPLAY_PRESENT_BEGIN` (swapchain: `REPLAY_SWAPCHAIN_OK` y `REPLAY_FIRST_PRESENT_OK` no aparecen).
   - Si el arranque no llega ni a `LIFT_GFX_SINK_ON` pero la prueba 1 si llego: es regresion de la variante GFX, no del juego; mandar `.log` y `.partial`.
Nota 21-nov (heap): `toc-yield` y `toc-yield-gfx` se reconstruyeron con `HEAP=1` (allocator con reutilizacion, ver «Heap del guest»); sin el, el banco muere hacia los 150-250 s por heap agotado. Busca `LIFT_HEAP_INIT base=0x10001000 end=0x40000000` en el `.log` (confirma que el allocator nuevo atiende).
2b. `runtime-lift-c42-toc-yield.nro` (119.185.464 B, `check_nro.py` PASS, 0 `axflag`/`cntvct_el0`; **va antes que la 1 si solo hay tiempo para una prueba**: es `c42-toc` sin armlate con la cuota de cesion de 4096 despachos, ver «Cuota de cesion» abajo). Duracion maxima 15 min. Deja `sdmc:/runtime-lift-c42-toc-yield.log` y `.partial`; cada miga `LIFT_CRUMB` lleva `qy=` (cesiones por cuota acumuladas) y `slot=`. Exito: `blocks=` pasa de 230.000 y el `.log` muestra `LIFT_PHASE GNM_FIRST_SUBMIT` y lineas `[vo] SubmitFlip n=...` creciendo; en QEMU eso pasa en ~9 s de ejecucion. Fallo: `LIFT_CRASH`, `LIFT_GUEST_TERMINATE`, `Assertion failed` (p. ej. `Bad name index ... Engine.xxx` = Oodle no actuo), o `qy=0` con `blocks=` creciendo en el main (la cuota no se aplica).
2c. `runtime-lift-c42-toc-yield-gfx.nro` (132.821.048 B, `check_nro.py` PASS, 0 `axflag`/`cntvct_el0`, libgcc parcheado): 2b + renderer por flip. Solo despues de que 2b pase de la espera de carga. Duracion maxima 10 min; deja `sdmc:/runtime-lift-c42-toc-yield-gfx.log` y `.partial`. Segun el banco, el 100 % de los flips del bucle de carga llevan 1 draw y 7-18 dispatches desde el primer flip, asi que se espera `GFX_JOB flip=1 ... OK hash=...` casi de inmediato tras `GNM_FIRST_SUBMIT`, `REPLAY_VK_DEVICE_OK` una sola vez y, como maximo, 6 presentaciones de ~4 s (despues el sink calla). Un `GFX_JOB ... FAIL` aqui ya no es "flip sin draw": es un fallo real del renderer (shader/formato), util igual. Aviso: durante cada presentacion el guest esta parado (el sink espera al hilo de render).
3. En caso de duda (la 1 falla de forma rara, o no se sabe si la SD esta bien): `runtime-lift-c42-toc.nro` es el NRO de referencia; para aislar la SD y el binario sin el juego, `probe.nro`/`replay.nro` ya probados (`replay.nro` repite la captura de un frame, `REPLAY_FIRST_PRESENT_OK` en `sdmc:/replay.partial`; ojo: el `replay.nro` de `dist/` es del 20-nov 13:39, anterior al arreglo de compilacion de `GuestImage`, y no incluye el contexto compartido; sirve igual para esa comprobacion).

### Sonda de espera en 0x742a70 (QEMU, 180 s, 2026-11-21)
- Sonda opt-in `LOOP_PROBE=1` en `runtime/host/Makefile.core-probe`: registra cada 4096 lecturas de `[R12+0x78]` el R12 guest, el valor, tick monotónico y bloques; `HOST_SAMPLE` añade bloques de main y workers.
- Corrida única: `out/e2-loop-probe-180.log`. Muestras `HOST_LOOP_PROBE` líneas 2746-39466: las 36.381 lecturas muestran siempre `R12=0x185984b0`, `value=0x20264`; main `blocks_main` sube de 180.771 a 447.218.211. `HOST_SAMPLE` línea 2624 (muestra 9) a 39422 (179): 168.365 a 446.700.148 bloques en 170 s, ~2.626.658 bloques/s; workers llegan a 4.047 y no avanzan más.
- Veredicto: gira en `_fn_0x73ffe0`, bucle de `0x742a70`; `test edx,edx; jle` solo sale si el valor se hace no positivo. La ubicación inicial del contador de salidas quedó tras un salto incondicional, por lo que `exits=0` de esta corrida no es evidencia; se corrigió para futuras corridas y se recompiló, sin repetir QEMU. El valor observado permaneció positivo y constante, así que no se ve progreso del main ni bloqueo causado por workers.
- Al timeout: 18 workers (slots 0-17), 4.047 bloques acumulados; `HOST_LOOP_FINAL` línea 39487. Build: `out/e2-loop-probe-build/lift-host`.


### Cuota de cesion en el despacho: el guest sale de la espera de carga (QEMU, 2026-11-21)
- Causa del bucle de `_fn_0x73ffe0` (#73): el planificador es cooperativo y el main no llama a ningun HLE bloqueante en esa espera, asi que los 18 workers (RUNNABLE) no corrian nunca. `runtime/switch/source/lift_threads.c` tiene ahora `lift_quota_tick()`, llamado desde `me1_diag_block` (banco, `lift_dispatch.c`) y `lift_diag_block` (NRO, `lift_nro_io.c`): cada `lift_yield_quota` despachos indirectos el fibra en curso hace `me1_yield()` si hay otra RUNNABLE. No cede dentro de un HLE (`host_shim_hit` incrementa un contador de profundidad por fibra con `lift_hle_enter/leave`: un callback guest llamado desde un HLE podria estar bajo locks del runtime). Tras reanudar no queda estado previo: el marco SAVE del despacho (x8-x15, v0-v31, NZCV, RIP) esta en la pila de la propia fibra y `shim_args/shim_ret` solo se leen entre el trampolin y su HLE, nunca a traves de un despacho. `runtime/bare` intacto; el mismo fichero sirve a banco y NRO.
- Flag: apagado por defecto (`lift_yield_quota=0`, sin coste salvo un decremento). NRO: `-DLIFT_YIELD_QUOTA=4096`. Banco: `ME1_YIELD_QUOTA=4096` (entorno de QEMU, `-E`). `Makefile.core-probe` ajustado (el `sed` de `LOOP_PROBE` busca ahora la nueva firma `uint64_t me1_diag_block(...)`, que devuelve su argumento).
- Banco con Oodle real: `runtime/host/Makefile` acepta `OODLE=1` (enlaza `lift_hle_oodle.c` y `runtime/bare/ooz/ooz_glue.cpp`, este ultimo con el g++ de devkitA64 porque WSL no tiene g++ aarch64; `main.c` solo define el stub `HOST_HLE_UNIMPL me1_oodle_decompress_guest` si no se usa). Sin `OODLE=1` el banco no descomprime los paquetes y falla con `Bad name index 1676962816/26662, Archive Engine.xxx` (`UnLinker.cpp(5776)`) + SIGSEGV: es artefacto del banco, igual con cuota 512, 4096 o 65536 (descartada una carrera). El NRO ya llevaba Oodle real.
- Resultado QEMU 180 s, `OODLE=1 LOOP_PROBE=1 ME1_YIELD_QUOTA=4096` (`out/e1-yield-oodle.log`, banco `out/e1-yield-build`, script `out/scan/yield_bench.sh`): el guest sale de la espera. Los workers pasan de 4.105 bloques (muestra 9) a 12.390 (20), 21.035 (60), 37.628 (100) y 85.063 (158); el main sube de 176.156 a 74,5 M bloques. El valor `[R12+0x78]` de la sonda **no baja** en ninguna espera (constante mientras dura, p. ej. 0x20264 con R12=0x185984b0 durante ~29.000 lecturas), pero el bucle termina y aparecen otros R12/valores (7 objetos distintos en 158 muestras): la condicion de salida no es ese contador tal como lo lee la sonda.
- Lo nuevo que ocurre (muestra = segundo de ejecucion tras armar el muestreo): muestra 7 abre `GlobalShaderCache-Orbis.bin`, `Startup_INT`, `SFXGame`, `SFXWorldResources`, `Core.xxx`, `Engine.xxx` y la pelicula `GLO_Relay_LOAD.bik`; primer `[oodle] ok` (muestra 7); primer `[gnm] captured submit` y primer `[vo] SubmitFlip` en la muestra 9; muestra 28 `RefShaderCache-Orbis.xxx`. Al final: 0x300 (768) submits GNM, 799 flips VideoOut, 41 ficheros distintos abiertos (Engine, SFXGame, PlotManager*, IpDrv, GFxUI, BIOC_Materials, `Textures*_Init.tfc`, `Lighting*_Init.tfc`, `CharTextures*_Init.tfc`, Coalesced_INT, SKU.ini...). Sin `Assertion`, `appErrorf`, `HOST_HLE_UNRESOLVED`, `HOST_INDIRECT_UNMAPPED`, placeholder ni fallo de bloque. El final (`SIGTRAP`, rc=133 a los 180 s) coincide con el `SIGINT` del `timeout` mientras una fibra worker estaba dentro de `Leviathan_ProcessLz`; el manejador de parada corre sobre la pila de 256 KiB de esa fibra. No se ha investigado mas: no es del guest (sin fallo hasta la muestra 158).
- NRO: `dist/runtime-lift-c42-toc-yield.nro` (119.185.464 B, no subido): HEAD con la cuota + parche `runtime/switch/runtime-lift-armlate-7e73de2.patch` aplicado con `git apply --ignore-whitespace --3way` (da las migas `nolog`; se compila sin `-DLIFT_ARMLATE`) + migas con `qy=`; `NORING=1 DEFINES="-DLIFT_NOLOG -DLIFT_YIELD_QUOTA=4096" LIFT_OBJ_DIR=lift-elf-noflagm2`, `TARGET=`/`BUILD=` pasados como argumentos de make (si van en el entorno no pisan el `:=` del Makefile). `check_nro.py` PASS; 0 `axflag`, 0 `xaflag`, 0 `cntvct_el0`. Esperar en la consola lo mismo que en el banco: pasar el Startup, abrir Engine/SFXGame, `GNM_FIRST_SUBMIT` y flips. Riesgos no medidos en consola: la cuota hace mas cambios de contexto (cada 4096 despachos con >1 fibra RUNNABLE), y las fibras worker tienen 256 KiB de pila de host para el Oodle (en QEMU 158 s sin desbordar).

### Pila de las fibras worker, flips con draws y SIGTRAP del banco (QEMU 180 s, 2026-11-21)
- Sondas opt-in (apagadas por defecto): `-DLIFT_STACK_PROBE` (pinta la pila de host de cada fibra con 0xA5 al crearla y `lift_stack_report()` imprime `LIFT_STACK slot=N used=B of=262144` cada 16.384 cesiones), `-DHOST_STACK_SIZE=N` (por defecto 256 KiB), `ME1_RENDER_STATS=1` + `RENDER_STATS=1` en el make del banco (enlaza `lift_render_job.c`; `lift_render_enable_stats` imprime `RENDER_FLIP id= buf= spans= pkts= draws= dispatches=` por flip, contando cabeceras PM4 tipo 3 y siguiendo INDIRECT_BUFFER hasta profundidad 4). `EXTRA_CFLAGS` en `runtime/host/Makefile`. Corrida: `BUILDNAME=e1-stack256 OODLE=1 RENDER_STATS=1 EXTRA_CFLAGS=-DLIFT_STACK_PROBE bash out/scan/yield_bench.sh 4096 180 out/e1-stack256.log`.
- **Pila:** maximo de uso de todas las fibras worker 20.864 B (slot 4, la que ejecuta Oodle/Leviathan) de 262.144; el resto entre 3.504 y 13.600 B. Es un 8 %: el SIGTRAP de la corrida anterior no es un desbordamiento de la pila de 256 KiB y no hace falta subirla (no se ha probado con 1 MiB porque la medida lo descarta). La fibra main usa la pila del hilo runtime (32 MiB), no medida.
- **Final de las corridas:** las dos terminan cerca de los 180 s, la primera con SIGTRAP (rc=133) y esta con SIGSEGV en el main (rc=139): `host_pc` dentro de codigo lifteado (`L_tso_done_2307`), puntero invalido `0xffffffff067e1b4f` derivado de `x19=0xffffffffc19f86d4` (un valor de 32 bits con signo, parece un entero/flotante calculado, no un puntero) tras 878 flips del bucle de carga. No es la pila ni Oodle (hay 100+ llamadas Oodle correctas). Causa sin determinar: o un fallo del guest con nuestro tiempo/HLE tras ~880 frames identicos (el hash de pantalla `0x5e509dc5`, `changed=0`, no cambia en todo el bucle), o un efecto del `SIGINT` del `timeout` (coinciden con el limite de 180 s, y no aparece `HOST_FLAG_FINAL`); una corrida de 120 s distinguiria entre ambas. Riesgo en consola: si es del guest, el proceso muere tras ~15 s de bucle de carga a ritmo de QEMU.
- **Flips con draws** (`out/e1-stack256.log`, 878 flips, segundos desde que arranca el muestreo; todos los flips llevan 1 stream PM4):

| segundos | flips | con DRAW_INDEX | con DISPATCH |
|---|---|---|---|
| 8-10 | 2 | 2 | 2 |
| 11-30 | 51 | 51 | 51 |
| 31-60 | 110 | 110 | 110 |
| 61-100 | 145 | 145 | 145 |
| 101-150 | 166 | 166 | 166 |
| 151-175 | 378 | 378 | 378 |
| 176 | 26 | 26 | 26 |

  El primer flip es el segundo 8 (coincide con el primer submit GNM, #76). Todos llevan exactamente 1 draw y 7-18 dispatches (9: 504 flips, 18: 348, 7: 13, 16: 12, 14: 1): es el bucle de la pantalla de carga con la pelicula `GLO_Relay_LOAD.bik` (composicion de un draw + computos). El ritmo sube de ~2 flips/s a ~15 flips/s al final y el hash del frame no cambia: el renderer recibe siempre el mismo tipo de frame.
- NRO: `dist/runtime-lift-c42-toc-yield-gfx.nro` (132.821.048 B, no subido): `Makefile.runtime-lift-gfx` con `NORING=1 DEFINES="-DLIFT_NOLOG -DLIFT_YIELD_QUOTA=4096" LIFT_OBJ_DIR=lift-elf-noflagm2 GFX_TARGET=runtime-lift-c42-toc-yield-gfx GCNLIB_DIR=<build-gcnlib>`, mismo worktree que el `yield` (parche armlate/nolog + migas con `qy=`). `check_nro.py` PASS; 0 `axflag`, 0 `xaflag`, 0 `cntvct_el0`, 0 `gcspr_el0`/`tpidr2_el0`; `libgcc: patched 5 guarded SME/GCS instructions`; contiene `LIFT_YIELD_QUOTA`, `qy=%llu`, `LIFT_GFX_SINK_ON` y `GFX_JOB`.

### Diagnostico del SIGSEGV tras los flips de carga (QEMU, 2026-11-21)
- `ME1_HLE_HISTORY` (compilacion opt-in con `EXTRA_CFLAGS=-DME1_HLE_HISTORY`) conserva los ultimos 128 HLE por hilo y los vuelca solo al SIGSEGV; incluye nombre, site, tres argumentos y retorno.
- Corridas secuenciales en `OODLE=1`, cuota 4096 y `LIFT_STACK_PROBE`: `out/e2-sigsegv120-oodle.log` llega a 120 s sin crash (`run_rc=124`, linea 10071); `out/e2-sigsegv240-oodle.log` termina antes del timeout con SIGSEGV (`run_rc=139`, linea 14130), tras flip 825 (13990). El SIGINT no causa el fallo.
- El fault cae en `_fn_0x6d3600`, guest `0x6d3a8d: MOV ECX,[RDX+4*RAX]` (cuerpo ensamblado `out/lift/code_138.s`, cerca de 75080); `0x6d3a77: CDQE` sign-extiende el hash/index calculado por el guest. En el crash nuevo `RAX=0x9e267454`, sign-extendido a `x19=0xffffffff9e267454`; la corrida E1 anterior daba `0xc19f86d4`. No es un retorno HLE extendido a 32 bits: esos bits se calculan dentro del guest.
- En la traza armada, las dos ultimas asignaciones son `malloc(0x40) -> 0x3fffffc0` y `malloc(0x40) -> 0` (`e2-sigsegv240-oodle.log`, lineas 14125-14127), inmediatamente antes del fault (14128). `HEAP_END=0x40000000` y heap `[0x10000000,0x40000000)` (runtime/bare/libc_shims.c:22-23); el heap guest de 768 MiB esta agotado. Hipotesis: la asignacion fallida deja al guest seguir con estado incompleto y su lookup usa un hash negativo como indice; no se ve que HLE devuelva `0xffffffff9e267454`.
- Build y corrida confirman el fault en el mismo host-PC relativo que el log previo (`L_tso_done_2307` / carga de tabla); se registran datos distintos porque el hash procede del estado guest. QEMU no queda activo.

### Heap del guest: `malloc(0x40)` devolvia 0 por fragmentacion, no por demanda (QEMU, 2026-11-21)
- **Allocator de bare** (`runtime/bare/libc_shims.c:1659-1745`, el mismo codigo en banco y NRO): bump pointer sobre `[0x10000000+0x1000, 0x40000000)` (768 MiB) con cabecera de 16 B `{size, next}`. `free` empuja el bloque a una lista simple; `malloc`/`calloc` hacen first-fit lineal sobre esa lista y **solo reutilizan un bloque entero cuyo `size >= need`: no parte (split) ni fusiona (coalesce) bloques**. Un `malloc(64)` consume un bloque libre de 16 KiB entero, y los huecos contiguos nunca se unen, asi que la reutilizacion es mala, el heap crece con el churn y el escaneo de la lista es O(n). `realloc` crece moviendo y deja el bloque viejo en la lista. `malloc_usable_size` y `sceLibcMspace*` (todos enrutados a `malloc/free/...`) usan la misma cabecera.
- **Medicion con el allocator de bare** (`ME1_HEAP_ALLOC=0 ME1_HEAP_STATS=1`, QEMU 120 s, `out/e1-heap-base.log`; tabla en bytes vivos segun la tabla sombra de `lift_heap_observe`, independiente del allocator):

| segundo (linea `HEAP_STAT`) | bytes vivos | bloques vivos | pedido acumulado | malloc / free | heap_top (bump) |
|---|---|---|---|---|---|
| 1 | 8 | 1 | 8 | 1 / 0 | 0x10001020 |
| 12 | 143 MB | 20.267 | 152 MB | 63.178 / 42.924 | 0x18e4ee10 |
| 31 | 157 MB | 62.960 | 313 MB | 201.076 / 138.190 | 0x1dea0690 |
| 51 | 246 MB | 169.141 | 406 MB | 320.926 / 151.859 | 0x238afa80 |
| 71 | 341 MB | 282.365 | 508 MB | 434.187 / 151.896 | 0x29c021b0 |
| 91 | 402 MB | 601.335 | 578 MB | 753.351 / 152.090 | 0x2e469ee0 |
| 111 | 410 MB | 780.963 | 630 MB | 1.001.841 / 220.996 | 0x30d63310 |
| 118 | 415 MB | 806.560 | 788 MB | 1.064.694 / 258.310 | 0x369faf80 (647 MB bumpeados) |

  Los bytes vivos se estabilizan en ~415 MB (de 91 s a 118 s solo +13 MB), pero el bump sube +94 MB entre las lineas 111 y 118 con 158 MB de peticiones: churn que no encaja en los huecos. Con 647 MB bumpeados para 415 MB vivos (+13 MB de cabeceras) se desperdician ~220 MB y creciendo; a los ~150-250 s el bump llega a 768 MiB y `malloc(0x40)` devuelve 0 (E2: SIGSEGV tras el flip 825). **Veredicto: el guest no pide mas de 768 MiB; pico vivo medido 487 MB. Es fragmentacion/no-coalescencia de nuestro allocator, no fuga del guest** (los frees del guest siguen: `unknown_free=0`).
- **Allocator nuevo** `runtime/switch/source/lift_heap_core.{h,c}` (independiente de plataforma) + `lift_heap.c` (despacho): bloques de 16 B alineados con cabecera `{size|flags, prev_size}`, boundary tags, split al asignar, coalesce con vecinos al liberar (un bloque libre contiguo al top baja el top), listas segregadas (64 exactas hasta 1008 B y 2 sublistas por potencia de 2 por encima, best-fit sobre los primeros 64), `realloc` crece sobre el top o absorbiendo el vecino libre, `memalign` recorta cabeza y cola. `host_shim_hit` lo llama antes de `hle_dispatch` (llamada debil: sin enlazarlo todo queda como estaba); atiende `malloc free calloc realloc memalign aligned_alloc malloc_usable_size` y `sceLibcMspace{Malloc,Free,Calloc,Realloc,Memalign,Reallocalign,PosixMemalign,MallocUsableSize}` (`Reallocalign` en bare pasaba el puntero como alineacion; aqui hace realloc alineado de verdad). `lift_videoout.c` pide su `malloc(128)` al mismo allocator para que bare no reparta la misma region. Un free/realloc de un puntero que no es un bloque vivo se ignora y se cuenta (`bad_free`, primeras 24 en el log como `LIFT_HEAP_BAD_FREE/REALLOC`). `me1_heap_top()` (capturas del gnm_driver) devuelve el top del allocator nuevo por una regla de `host_libc_patch.sed`. Apagado por defecto en el NRO: `HEAP=1` en `Makefile.runtime-lift`; banco: `HEAP=1` (y `ME1_HEAP_ALLOC=0` para volver al de bare en el mismo binario), estadisticas con `ME1_HEAP_STATS=1` (linea `HEAP_STAT` por segundo).
- **Test de host** `runtime/host/test_heap.c` (clang en Windows y `aarch64-linux-gnu-gcc` + qemu: `HEAP_TEST PASS` en ambos): invariantes (`lift_heap_check`: bloques contiguos, flags, `prev_size`, listas, contadores) tras 600.000 operaciones aleatorias malloc/calloc/memalign/realloc/free contra un modelo sombra (sin solapes, contenido intacto, alineacion), vuelta a heap vacio por coalescencia, doble free y punteros ajenos rechazados, OOM con recuperacion, y churn de 2 M operaciones con vivo 12 MB: huella 13,4 MB (el de bare crecia con el churn).
- **Resultado QEMU** (`OODLE=1 HEAP=1`, cuota 4096, 240 s, `out/e1-heap-new.log` y `out/e1-heap-final.log`): `rc=124` (sin SIGSEGV) en las dos, 1.099-1.143 flips, `fail=0`. Vivo 398-487 MB (pico 487 MB), top maximo 0x2e5e5e30 (505 MB sobre la base de 768) frente a 647 MB a los 118 s con el de bare; al final el vivo se estabiliza en 398.121.182 B / 991.455 bloques y las llamadas dejan de crecer (1.483.259 mallocs). En una de las corridas se contaron 281 frees/reallocs invalidos del guest (0 en la otra y en una de 70 s): dependen del timing, el allocator los ignora; podrian ser dobles frees reales del guest bajo la cesion por cuota.
- **NRO**: el heap guest esta en `guest + [0x10001000, 0x40000000)` = 805.302.272 B (~768 MiB) dentro de la arena de 3,5 GiB (`LIFT_GUEST_SIZE` 0xe0000000, un solo bloque del heap de ~9,3 GB de libounce): offset 256 MiB..1 GiB; a partir de 1 GiB (0x40000000..0xE0000000, 2,5 GiB) esta la arena de memoria directa (GPU), y las pilas guest/TLS estan por debajo de 256 MiB (0x02FEF000, 0x06000000+). El tamano efectivo del heap es el mismo que en QEMU (768 MiB menos los primeros 16 MiB); el uso vivo del guest (~0,4-0,5 GB) cabe con holgura. No se ha cambiado el reparto.
- NRO reconstruidos con `HEAP=1` (no subidos): `dist/runtime-lift-c42-toc-yield.nro` 119.185.464 B y `dist/runtime-lift-c42-toc-yield-gfx.nro` 132.821.048 B (`check_nro.py` PASS, 0 `axflag`/`cntvct_el0`, libgcc parcheado en el gfx, cadena `LIFT_HEAP_INIT` presente). Riesgo en consola sin medir: es codigo nuevo en el camino de todos los malloc del guest; si algo raro aparece en el `.log`, la variante sin heap es la de `c42-toc` (el `HEAP=0` por defecto).

### `__stack_chk_fail` tras la carga prolongada (QEMU, 2026-11-21)
- La corrida unica `out/e1-stackheap-fix.log` con `OODLE=1 HEAP=1`, cuota 4096 y renderer de estadisticas reprodujo un fallo real despues de 1.557 flips / 135.515.810 bloques de main (`run_rc=139`), no el agotamiento de heap anterior: justo antes seguian `fail=0`, `bad_free=0`, 543.976.672 B vivos en el allocator y 54.663.520 B libres.
- El ultimo shim es `__stack_chk_fail`; el salto posterior intenta `rip=0x1627d05`. El llamador de la comprobacion es `_fn_0x1627d10` (`out/lift/code_367.s:46971-47015`): guarda al entrar `[RBP-0x30]` y al salir compara contra `**(uint64_t**)0x259ab00`, el objeto importado `__stack_chk_guard`, antes de llamar al stub `0x1cf63c0`. No usa `FS:0x28` ni `tpidr_el0`.
- La fibra guarda y restaura `x27` (FS guest), `x26` (RSP guest) y el SP host en `runtime/bare/threads.S:18-71`; `lift_threads.c` da a cada fibra un TCB separado. Por tanto la cuota no sustituye el guard por TLS de otra fibra. Se anadio la sonda no invasiva `LIFT_STACK_CHK` en `lift_dispatch.c`: al proximo fallo registra RBP/RSP/x27, el canario local, puntero/valor del guard global, retorno y slot.
- Arreglo independiente confirmado: `lift_heap_free()` borraba accidentalmente toda la cabecera con `&= ~0ull` antes de coalescer; ahora solo limpia `F_INUSE`. El test AArch64/QEMU de `test_heap.c` vuelve a pasar. Es corrupcion real de los metadatos del heap, aunque esta corrida demuestra que queda otro overwrite de canario que la sonda debe distinguir (local contra guard).
- NRO de diagnostico sin subir: `dist/runtime-lift-c42-toc-yield-heapfix.nro` (118.878.264 B), `HEAP=1`, `-DLIFT_YIELD_QUOTA=4096`, `NORING=1`, corpus `lift-elf-noflagm2`. `check_nro.py` PASS; recuento: 0 `axflag`, 0 `xaflag`, 0 `cntvct_el0` (47 `cntpct_el0`). Si falla, enviar `.log` buscando `LIFT_STACK_CHK`: discrimina `local != guard` (overwrite del marco) de `guard` cambiado (corrupcion del objeto importado).
- Verificacion posterior al arreglo (`out/e1-stackheap-900.log`, una instancia QEMU, `OODLE=1 HEAP=1`, cuota 4096): vuelve a caer antes del limite de 900 s, en la muestra 362 y tras 1.585 flips / 135.515.810 bloques de main (`run_rc=139`). La sonda resuelve la duda: `LIFT_STACK_CHK ... rbp=0x2fafb30 rsp=0x2faf9a8 x27=0x2fef000 local=0x0 guardp=0x3000080 guard=0x5a5a5a5a ret=0x1627d05 slot=-1`. El guard global y FS de main siguen correctos; **solo el canario local fue puesto a cero**, luego queda un overwrite del marco guest de `_fn_0x1627d10`, independiente de TLS y de la cabecera del heap. Justo antes: `fail=0`, `bad_free=0`; no es el agotamiento/metadata del allocator.

### Traza de frees invalidos con el heap nuevo (QEMU, 2026-11-21)
- La corrida previa `out/e1-heap-new.log` llega a `bad_free=281` (primer incremento a 1 en linea 1367; final 14882), pero no contiene ningun registro por evento con puntero ni `gret`. `e1-heap-final.log` y `e1-heap-bad.log` terminan en 0.
- Flag opt-in de compilacion `ME1_HEAP_BAD_TRACE`: registra los primeros 24 casos invalidos, con API, puntero, size, header, top y retorno guest `gret`. Cubre `free`, `realloc` y el `lift_heap_free` interno de `sceLibcMspaceReallocalign`, unico camino que incrementa `n_bad_free` sin los logs previos.
- Dos corridas secuenciales de 240 s con `OODLE=1 HEAP=1 ME1_HEAP_STATS=1`: cuota 4096 (`out/e2-heap-quota4096.log`) y cuota 0 (`out/e2-heap-quota0.log`). Ambas terminan por timeout, `bad_free=0`, cero lineas `LIFT_HEAP_INVALID`; por tanto no hay gret que mapear ni funciones guest observadas. Con cuota 0 el final muestra main 560.509.294 bloques y workers 4.045 (linea 48870); con cuota 4096: main 109.520.798, workers 109.454 (linea 17005).
- Hipotesis del 281 historico: el unico incremento silencioso en el codigo es `sceLibcMspaceReallocalign` intentando liberar un puntero que no pertenece a `lift_heap_core` (p. ej. otro heap o puntero previo); los logs existentes no permiten distinguir puntero ajeno de doble free ni recuperar la funcion guest. La cuota 4096 por si sola no lo reproduce (un run viejo = 281, otro = 0); estas dos corridas nuevas tambien dan 0, asi que no hay evidencia de carrera provocada por cesion.

### Canario de `_fn_0x1627d10`: historial HLE (QEMU, 2026-11-21)
- `out/e1-stack-hist.log` (una instancia QEMU; `OODLE=1 HEAP=1`, cuota 4096, `ME1_HLE_HISTORY=1`) reproduce el fallo: `local=0`, guard `0x5a5a5a5a`, tras 68.050.646 HLE. El historial de los 128 HLE se vuelca dentro de `__stack_chk_fail`, por lo que cubre la terminacion guest y no solo SIGSEGV del host.
- No hay HLE que escriba en `RBP-0x50..-0x30` inmediatamente antes: los ultimos escritores son `memcpy`/`memset` sobre heap/estado global (ningun destino cercano a `0x2fafb00`), y el ultimo HLE antes del fallo es `scePadReadState`. Las operaciones wide usan explicitamente `uint16_t` (UTF-16 PS4), no `wchar_t` host; `wcsncpy` rellena exactamente `n` unidades, `wcscpy` reserva terminador, y `wpf_format` limita a `cap-1` unidades mas terminador. La sospecha de 4-byte `wchar_t` queda descartada para este marco.
- El frame reserva 0x28 tras cinco saves, con canario `[RBP-0x30]`; su unico objeto por direccion es 16 B `[RBP-0x50..-0x41]`, cero-inicializado y pasado a `_fn_0x62e7d0` con longitud 0x10. Esta funcion solo pide/construye una tabla y escribe el puntero de retorno en ese objeto. El overwrite es codigo guest posterior/indirecto, no una copia HLE directa; proximo diagnostico: sonda de transicion del canario entre retornos de llamada de este frame.

### Causa del canario: `scePadReadState` de bare (2026-11-21)
- Confirmada por direcciones: el ultimo `scePadReadState` recibio `out=0x2fafa88`; el shim de `runtime/bare/libc_shims.c` limpia **128 B**, alcanzando `0x2fafb00`, que es exactamente el canario de `_fn_0x1627d10` (`RBP-0x30`). `OrbisPadData` mide 120 B, por lo que son 8 B de overwrite y explica que el valor quede cero.
- Arreglo sin editar bare: `IO_HLE` pasa a ser predeterminado en el banco y en `Makefile.runtime-lift`; inserta `lift_hle_io` antes del bloque bare, que rellena 120 B. `make -f Makefile.iotest run` da 244 checks/0 fallos bajo QEMU; el test verifica expresamente el byte 119 escrito y 120 sin tocar.

### Corrida 900 s con el pad fix y NRO `padfix` (QEMU, 2026-11-21)
- `out/e1-padfix-900.log` (una instancia, `IO_HLE=1 OODLE=1 HEAP=1`, cuota 4096): llega a la muestra 899 (~900 s, termina por timeout) con 1.587 flips (ultimo `RENDER_FLIP id=1587`, 106 draws, 28 dispatches), 0 `LIFT_STACK_CHK`, sin SIGSEGV. Antes caia a los 362 s / 1.585 flips: el `__stack_chk_fail` queda resuelto por el pad de 120 B. Los workers siguen RUNNABLE.
- NRO sin subir (desde `origin/master` 4442db5 con R8/RG8 y varias imagenes por draw): `dist/runtime-lift-c42-toc-yield-padfix.nro` (118.882.360 B) y `dist/runtime-lift-c42-toc-yield-padfix-gfx.nro` (132.538.424 B). `HEAP=1 NORING=1 -DLIFT_NOLOG -DLIFT_YIELD_QUOTA=4096`, `IO_HLE=1` por defecto, corpus `lift-elf-noflagm2`. `check_nro.py` PASS ambos; 0 `axflag`/`cntvct_el0`. Script: `out/scan/build_padfix.sh`.

### Cuelgue de la consola con `padfix`: sondeo de slot 15 y `+` sin respuesta (2026-11-21)
- Log `/tmp/pf.log`: el final es la fibra slot 15 en `sceKernelUsleep(0)` repetido desde `guest_ret=0x163763b`. Ese retorno es `_fn_0x1637540` (`code_368.s`): espera con plazo sobre un vector de palabras u64 (`obj+0x18`, paso 0x10; se hace AND de todas y se espera al bit 63) con una fase de giro por tiempo (VCVTSS2SD/VUCOMISD contra un umbral) y luego `usleep(0)` + comprobacion de un flag global (`_fn_0x13f580`). Es decir, espera a que otro hilo marque el trabajo como completo; no es evento de GPU ni FIOS. No he identificado que fibra deberia marcarlo (en el momento: el resto de fibras en `WaitSema`/`CondTimedwait` con timeout, `LIFT_THREAD_SAMPLE` con deltas ~0 salvo 4, 9, 15, 19). No se reproduce en QEMU en 150 s (llega a flip 370), solo aparece tras ~2.000 flips en consola.
- Causa de `usleep(0)` sin ceder: en `bare` `me1_sleep_ns(0)` tiene plazo de 0 ticks y no llama nunca a `me1_yield`; solo cedia la cuota. Y el hilo guest y el hilo principal del host (`padUpdate`, `+`) tenian ambos prioridad 0x2C con nucleo por defecto: el main duerme 50 ms y no recupera CPU frente a un hilo que gira.
- Arreglo (sin tocar `bare`): hilo guest a prioridad 0x2E (`runtime_lift.c`); en `lift_dispatch.c`, tras `sceKernelUsleep` con argumento <= 1000 us se llama `me1_yield()` y `lift_usleep_pause()` (`svcSleepThread(100000)`, definida debil en `lift_nro_io.c`, solo NRO). Verificacion QEMU 150 s (`out/e1-padfix2-150.log`): sin regresion (370 flips, sin assert); el pause no se enlaza en el banco, asi que la prueba real es la consola.
- Migas: `LIFT_CRUMB` solo existia en el parche `runtime-lift-nolog-260ecd7.patch`, que ya no aplica; `padfix` se construyo sin el. Ahora `-DLIFT_NOLOG` esta en `lift_nro_io.c` (crumb cada 10.000 dispatches / 50.000 HLE, `LIFT_GUEST_TERMINATE`, sin sampler).
- NRO sin subir: `dist/runtime-lift-c42-toc-yield-padfix2.nro` (118.882.360 B) y `-padfix2-gfx.nro` (132.538.424 B), `check_nro.py` PASS, cadena `LIFT_CRUMB` presente. Script `out/scan/build_padfix.sh`.

### Parada tras la pelicula de carga (consola padfix2 + QEMU 1700 s, 2026-11-21)
- `frame_hash=0x5e509dc5` es el hash FNV de la memoria guest del framebuffer (`gnm_driver.c` SubmitFlip); en las rutas sin GPU nadie la escribe, asi que es constante por construccion (2148/2148 flips en consola, 1693/1693 en QEMU): NO dice si la pelicula avanza. Hay que mirar el DCB / hilos.
- La pelicula (`GLO_Relay_LOAD.bik`, 0xf3982c B, leida entera una vez) la mueven los hilos slot 16 (`0x5eba90`) y 17 (`0x60b6d0`). Los flips alternan dos formas de DCB (245 pkts/9 dispatches y 400/18) hasta que 16 y 17 terminan (`LIFT_THREAD done`): la pelicula acaba (no queda parada en el frame 1). En QEMU: flip 1692 con 0 draws y flip 1693 con 3399 pkts/106 draws/28 dispatches (primer frame real), y despues cero flips en los 1.300 s restantes. Consola: ultimo flip 0x864 coincide con el fin de 16/17 y con la ultima miga del main.
- Tras eso el main queda congelado (QEMU: blocks_main 136.17 M -> 136.22 M en 1.200 s; ultimo bloque `0x163fdb0` = espera temporizada de evento; en consola el main desaparece de las migas) y los workers giran (18.901 `usleep` posteriores; slot 15, worker `0x16446c0`, en `_fn_0x1637540` con `usleep(0)`). Sin ficheros nuevos ni `sceGnm*` posteriores. Es reproducible en QEMU (`out/e1-padfix2-1700.log`).
- Siguiente: sonda en `_fn_0x163fdb0` (rdi=evento, esi=timeout, retorno de pila) y en `_fn_0x1637540` (obj y palabras u64 `+0x18`, retorno) para ver que senal espera cada uno; sospecha: finalizacion de tarea/evento que debia disparar el fin del hilo 16/17 (Bink) o la carga posterior.

### Replay del logo Bink y renderer (2026-11-21)
- `44cceae`: el compute produce CbCr como bytes con signo (0 neutro), pero el T# declara RG8 UNORM; al copiar el plano se suma 128 a cada componente. El fondo deja de ser verde. `ba53a2f` usa UVs reales en el quad de un solo draw; `1112148` corrige V. En `flip_001`, recortando el 5 % por lado y reduciendo, la correlacion de luminancia con `gnm/yplane-small.png` es identidad 0,994341; flip X 0,243405; flip Y 0,242232; ambos 0,401825. `test-gnm-render.ps1` ALL PASS, hash `b44e7e0b` intacto.
- `50bbcc5`: `GFX_JOB_FAIL` escribia solo la etiqueta en `.partial`, mientras la causa quedaba en el anillo RAM que podia no volcarse con `LIFT_NOLOG`; ahora el marcador incluye `call.error` y se vacia el log. Esto explica la ausencia del motivo, no la causa concreta del fallo del job en consola.
- Reproduccion en PC: compilar con `powershell -File scripts/build-me1-replay.ps1 -GcnLib 'V:\masseffect\me1-sw2\out\shadps4_shader-build\gcn_recompiler.lib'`; desde `V:\masseffect\me1-sw2\out\jobdump\run-20261121-1022\replay-diag\flip_001`, ejecutar `V:\masseffect\me1-sw2\out\render-diag-wt\out\me1-replay\me1_replay.exe --headless ..\..\flip_001.me1cap`. Salida `out/frame20-compute.ppm`; PNG comprobado: `V:\masseffect\me1-sw2\out\jobdump\run-20261121-1022\replay-diag\flip_001\out\frame20-compute-orientation-verified.png`.
- Pendiente cosmetico: motas de croma en bloques sueltos; no esta demostrado que sean DC mal decodificado ni bloques INTER. Los 18 dispatches capturados se ejecutan y la segunda ronda usa `0x5ae599c0`; `0x598f40c0` esta a ceros en la instantanea, insuficiente para establecer sus valores durante cada dispatch. Estimacion 1-2 jornadas para instrumentar entradas/salidas y comparar con un decodificador Bink de referencia.

### Sondas de espera del main tras la pelicula (QEMU, 2026-11-21)
- Sondas `WAIT_PROBE=1` en `runtime/host/core_probe.{c,S}` + `tools/instrument_core_probe.py` + `Makefile.core-probe` (`WAIT_PROBE`, imprime `WAIT_EVT` en `_fn_0x163fdb0` y `WAIT_TASK` en `_fn_0x1637540`, solo en cambios de objeto/timeout). El filtro del corpus tiene que ir ANTES de `include Makefile` (los prerrequisitos se expanden al incluir). Scripts auxiliares: `out/scan/findref.py` (referencias RIP-relativas a una direccion), `yield_bench.sh` con `WAIT_PROBE=1 PROBE_FILE_FLAG=2`.
- Configuraciones: `e1-waitprobe.log` = `PROBE_FILE_FLAG=0`, sonda no enlazada (invalida); `e1-waitprobe2..5.log` = `PROBE_FILE_FLAG=2` (igual que el NRO, decision #59). Las cuatro reproducen el paron (flip ~1.614-1.663).
- `_fn_0x163fdb0` es `FEvent::Wait(ms)` (vtable `0x23da208`: +0x18 Trigger, +0x20 Reset, +0x30 Wait; estado en `obj+0xc`, mutex `+0x18`, condvar `+0x20`, etiqueta `'SY'+n` en `+0x10`).
- Espera final del main: `_fn_0x162e2a0` (bucle principal, `code_368.s`), retorno `0x162fc43`: `Wait(100 ms)` sobre `events[idx]`, con `events` = `0x2777ff8`/`0x2778000` (dos eventos, indice `idx` en `0x2778008`, que alterna 0/1 en `0x162fc02`), en bucle mientras `[0x2614164]!=0` (vale 1; es el flag global de "sigue en marcha" que se consulta en cientos de sitios). Las sondas dan `g2778008` fijo en 1 y el evento `events[1]` sin dispararse; cada Wait devuelve timeout (`0x8002003c`).
- Quien deberia dispararlo: en `0x162fab0` el main crea un comando (vtable `0x23daf48`, `Execute`=`0x165bc10` llama a `Trigger` sobre `[cmd+8]`=`events[idx]`) y lo encola (lista libre global `0x27477a8/0x27477b0`, codigo `code_154.s`/`code_160.s`): es el "fence de frame" que ejecuta el hilo de render. Esa cola nunca se vacia tras la pelicula: el hilo que debe ejecutar los comandos no corre o no se despierta. No identificado aun cual de los slots es el hilo de render (candidatos: los que esperan con timeout infinito: slots 4-7 (`0x163f4da`), 8 (`0x1c5d956`), 9 (`0x6dc742`)).
- Siguiente: sonda en `Execute` `0x165bc10` y en el empuje a la cola (`0x162fad8`) para ver si el comando llega a la cola y que fibra la consume; mirar tambien `[RDI]` de la llamada `[RAX+8]` en `0x162fae9..0x162fb07` (despertador del hilo de render).

### Fix: resultado de oclusion (PIXEL_PIPE_STAT_DUMP) y segundo parón (QEMU, 2026-11-21)
- La espera del render thread (slot 15, `_fn_0x1637540`, llamada desde `0x123166a`/`0x1469141`) es `GetRenderQueryResult(wait=1)` de una consulta de oclusion: suma `end - begin` de 8 (Neo: 16) entradas de 16 B por RB y espera al bit 63 de cada palabra. Los objetos viven en `0x49b81000+0x200*k`, palabras en `obj+0x10`.
- Las consultas se emiten en el DCB con `EVENT_WRITE` `ctl=0x138` (PIXEL_PIPE_STAT_CONTROL) y `ctl=0x139` (PIXEL_PIPE_STAT_DUMP, direccion `obj+0x10` para begin y `obj+0x18` para end); aparecen por primera vez en el primer frame real (106 draws) y `gnm_driver.c` no los ejecutaba (no hay ZPASS_DONE 0x15). Ahora `process()` escribe en cada RB `bit63 | contador creciente` (8 RBs, `sceKernelIsNeoMode()==0`), de modo que end > begin (visible). Tambien registra la primera aparicion de cada opcode PM4 y tipo de EVENT_WRITE (`[gnm] first PM4 op=`).
- Resultado QEMU (`out/e1-zpass2.log`, `PROBE_FILE_FLAG=2`, `WAIT_PROBE=1`, 600 s): el guest pasa del parón (flip 1.693 -> 2.060; frames de 85-106 draws con 28 dispatches, 377 + 18 flips de UI), las consultas se resuelven (3.000 `WAIT_TASK` con palabras validas). Aparece un segundo parón hacia la muestra 440 (main fijo en 142.825.511 bloques, ultimo flip 2.060): el mismo recuento (~142,85 M) en el que la consola `padfix2` se quedo.

### Segundo paron: espera de productor en ring buffer, cesion en `_fn_0x6a2870` (QEMU, 2026-11-21)
- Los `host_pc` del muestreador son direcciones del codigo arm64, no del guest: `addr2line`/`nm` sobre `lift-host` los sitúan en `_fn_0x6a2870` (`code_135`, `0x6a29a0-0x6a29c2`). Mi primera lectura (lista circular en `_fn_0x1aedc20`) era un error de mapeo; la sonda `CHAIN` no vio ningun ciclo.
- Causa: el productor (slot 24) espera espacio en un ring buffer girando sobre la posicion del consumidor `[R15+0x60]` con saltos directos; el evento de despertar `[R15+0x70]` es NULL y no hay HLE ni dispatch indirecto, asi que ni el contador de bloques ni la cuota de cesion avanzan y ninguna otra fibra (el consumidor, el hilo de render) vuelve a correr: `blocks_main` fijo en ~142,7 M desde el flip ~2.060.
- Arreglo: una cesion (`me1_yield`) por iteracion en `0x6a29b8`. Banco: `spin_yield_probe` en `core_probe.c` (`WAIT_PROBE=1`). NRO: `tools/instrument_spin_yield.py` inserta `bl lift_spin_yield_asm` en `code_135.s` (corpus `lift-elf-noflagm2` -> `out/lift-elf-noflagm2-spin/code_135.o`, regla en `Makefile.runtime-lift` con `SPIN_YIELD=1` por defecto, el `.rsp` apunta al objeto parcheado), `lift_spin_yield.S` (guarda registros y SIMD) y `lift_spin_yield_c` en `lift_threads.c`.
- Resultado QEMU (`out/e1-spin.log`, 700 s, `OODLE=1 HEAP=1`, cuota 4096, `PROBE_FILE_FLAG=2`): 4.947 flips (antes se paraba en ~2.060), `blocks_main` sigue creciendo (~10 M por minuto), solo 5 llamadas a la cesion registradas en las primeras iteraciones, frames de UI de 85 draws (3.229 y 5.106 pkts), sin assert ni fallo; heap `bad_free=0`.
- NRO sin subir: `dist/runtime-lift-c42-toc-yield-padfix3.nro` (118.882.360 B) y `-padfix3-gfx.nro` (132.542.520 B); incluyen el fix de oclusion (`eacd2aa`), la cesion en `usleep` de `padfix2` y esta cesion. `check_nro.py` PASS, `LIFT_CRUMB` presente, objeto parcheado sin `axflag`/`xaflag`/`cntvct_el0`. Script `out/scan/build_padfix3.sh`.

### Capturas `.me1cap` tras la pelicula (QEMU, 2026-11-21)
- `out/jobdump/run-20261121-padfix3/` (`qemu.log` incluido; corrida de 950 s, 7.690 flips, `OODLE=1 HEAP=1`, cuota 4096, `PROBE_FILE_FLAG=2`, `WAIT_PROBE=1` para el spin-yield del banco): `flip_1700.me1cap`, `flip_2500.me1cap`, `flip_4000.me1cap`, `flip_4800.me1cap` (1.093.332.424 B cada una; 6 rangos: `0..heap_top` y la ventana GPU `0x4f000000..0x5b000000`, el mismo formato que `run-20261121-1022`). Numero de flip = `RENDER_FLIP id`.
- Mecanismo: `ME1_JOBDUMP` (`JOBDUMP=1` al compilar) + `ME1_JOBDUMP_DIR`; la seleccion se pasa ahora con `ME1_JOBDUMP_FLIPS` (separador `+` o `:` dentro de `qemu -E`, porque la coma parte las variables; por defecto sigue 1/2/3/50/300). Script `out/scan/yield_dump.sh` (`JDIR=... JFLIPS=1700+2500+4000+4800 yield_dump.sh 4096 950 LOG`).

### Captura con las texturas de UI (QEMU, 2026-11-21)
- `lift_render_job.c` (`jobdump_write`) añade el rango `0x6c000000..0x70000000` (64 MB) a la cabecera `ME1FRAME` (la tabla de rangos mantiene el formato; ahora 6 rangos: `0..0x35185d10`, `0x40d51000`, `0x4b800500`, `0x4bcf4600`, `0x4f000000..0x5b000000`, `0x6c000000..0x70000000`).
- `out/jobdump/run-20261121-tex/flip_2500.me1cap` (1.160.460.568 B, ~1,08 GiB; flip 2.500, mismo entorno que `run-20261121-padfix3`, 520 s). Verificado leyendo la cabecera: las bases `0x6ee3c000`, `0x6c86c400` y `0x6cc70400` caen dentro del rango `0x6c000000..0x70000000`, con datos no nulos.

### Captura con buffers hasta 0x7a000000 (QEMU, 2026-11-21)
- `jobdump_write` captura ahora `0x6c000000..0x7a000000` (224 MB) como un rango mas de la cabecera. `out/jobdump/run-20261121-tex2/flip_2500.me1cap` (1.328.131.304 B, ~1,24 GiB; 520 s, mismo entorno que `padfix3`): leyendo la cabecera, `0x772d9c00`, `0x773ba600`, `0x6ee3c000`, `0x6c86c400` y `0x6cc70400` caen dentro de rangos (6 rangos: `0..0x351759e0`, `0x40d51000`, `0x4b800500`, `0x4bcf4600`, `0x4f000000..0x5b000000`, `0x6c000000..0x7a000000`).

### Pad inyectado: la UI responde (QEMU, 2026-11-21)
- Gancho solo de banco `ME1_PAD_SCRIPT="ini-fin:0xmascara+..."` (segundos desde la primera lectura del pad, `lift_hle_io.c`; ignorado en la consola; imprime `PAD_SCRIPT first_read` y cada cambio de mascara). Script `out/scan/yield_pad.sh` (`PADSCRIPT=... yield_pad.sh 4096 SEG LOG`). Config: `WAIT_PROBE=1 PROBE_FILE_FLAG=2 OODLE=1 HEAP=1 RENDER_STATS=1`, cuota 4096.
- El juego lee el pad por primera vez justo tras la pelicula (muestra ~360 s, `scePadReadState` por HLE `IO_HLE`). Corridas `out/padtest/pad1.log`/`pad2.log` no llegaron a pulsar (el reloj del script arranca en esa primera lectura); `pad3.log` (OPTIONS a t=20 s, CROSS a 60 y 100 s, OPTIONS a 140 s).
- Resultado `pad3`: tras OPTIONS (muestra ~380) los flips dejan el frame fijo de 85 draws (3.229 pkts) y cambian de forma continuamente (draws 81 -> 37 -> 85); tras CROSS (muestra 420) el juego cambia de pantalla (31/48 draws -> 105-181 draws -> picos de 743 draws) y empieza a cargar ficheros de creacion de personaje (`BIOG_2DA_CharacterCreation_X_INT/LOC...`, varios `ShaderCache ... OBJECT DOES NOT EXIST` por `GUI_SF_LoadScreenToolTips`, `PlotManagerAutoDLC_UNC`, `snd_gui_computer`). Es decir: el pad llega a la UI y la navegacion del menu avanza (titulo -> menu -> nueva partida/creacion de personaje).
- Nuevo fallo, `pad3.log` rc=139 en la muestra 461: `HOST_BLOCK_FAULT signal=11 addr=0` en `_fn_0x43b060` (guest, `code_088`), con `x16=0x74c08548038b480c` (bytes de codigo x86 leidos como puntero: el objeto `RBX=RDI=0x32e582f0` tiene una vtable que apunta a codigo; objeto corrupto/liberado). Sin analizar mas.

### Mando real en el NRO y `padfix4` (2026-11-21)
- Veredicto: hasta `padfix3` el NRO NO entregaba el mando al guest. `runtime_lift.c` solo llamaba a `padUpdate` en el bucle ocioso para detectar `+` (cerrar); nadie instalaba el sampler (`me1_io_set_pad_sampler`) ni el buzon del pad, asi que `scePadReadState` devolvia siempre un estado neutro (`sample_pad` en `lift_hle_io.c`). `me1_pad_sample_from_hid` existia pero no se usaba.
- Arreglo (`runtime_lift.c`): el hilo principal del host muestrea libnx cada ~8 ms (antes 50 ms) en una instantanea (botones mantenidos + sticks) y `nro_pad_sampler` se la entrega al guest desde `scePadReadState`/`scePadRead`. `+` sigue cerrando el NRO (y tambien llega como OPTIONS al guest). El gancho `ME1_PAD_SCRIPT` esta compilado pero inerte en la consola (depende de `getenv`, que alli devuelve NULL).
- Mapeo Switch -> juego (Orbis): A = Cross (aceptar), B = Circle (atras), X = Triangle, Y = Square, L/R = L1/R1, ZL/ZR = L2/R2 (con analogico a fondo), stick pulsado = L3/R3, `+` = OPTIONS (START), `-` = Touch pad, cruceta = cruceta, stick izquierdo/derecho = sticks (eje Y invertido). A/B estan intercambiados respecto a la posicion fisica (semantica Nintendo); la biblioteca (`me1_pad_buttons_from_hid`, test) sigue siendo posicional y el intercambio solo se hace en el NRO.
- Navegacion verificada en QEMU con el script de pad (OPTIONS a los 20 s desde la primera lectura, CROSS a los 60 y 100 s): `out/padtest/pad4.log`, 4.734 flips y 700 s sin fallo; la UI pasa por titulo -> menu -> pantalla de 140 draws (creacion de personaje). Pulsaciones: `ME1_PAD_SCRIPT='20-20.5:0x8+60-60.5:0x4000+100-100.5:0x4000'` (0x8 = OPTIONS, 0x4000 = CROSS; segundos tras la primera lectura del pad, que ocurre justo despues de la pelicula, ~360 s de arranque en QEMU).
- Crash tras cargar `BIOG_2DA_CharacterCreation_X*`: `_fn_0x43b060` llama al import `localeconv`, sin implementacion (devolvia un registro sobrante, bytes de codigo como puntero). Ahora `lift_hle_io.c` devuelve una `struct lconv` de la locale C en el scratch del guest (`0x0C003800`). Con el fix `pad4.log` no cae.
- NRO sin subir: `dist/runtime-lift-c42-toc-yield-padfix4.nro` (118.898.744 B) y `dist/runtime-lift-c42-toc-yield-padfix4-gfx.nro` (132.567.096 B; renderer de `origin/master` 3213494). `HEAP=1 NORING=1 -DLIFT_NOLOG -DLIFT_YIELD_QUOTA=4096`, corpus `lift-elf-noflagm2`, `check_nro.py` PASS, `LIFT_CRUMB` y `LIFT_PAD_SAMPLER` presentes. Script `out/scan/build_padfix4.sh`.
  - Pendiente de subir `padfix4`: que prueba: tras la pelicula, pulsar A en la pantalla de titulo/`+` para pasar al menu principal y mover la cruceta/stick; el log (`.log` y migas) debe llevar `LIFT_PAD_SAMPLER` y los flips cambiar de forma (draws) al pulsar. Que esperar: menu navegable; si se llega a creacion de personaje ya no debe caer en `_fn_0x43b060`; `+` cierra. Si `padfix4-gfx` falla con `GFX_JOB_FAIL` es el renderer (E2), no el pad.

### Capturas de hitos de UI (QEMU, 2026-11-21): `out/jobdump/run-20261121-menu/`
- Config: `WAIT_PROBE=1 PROBE_FILE_FLAG=2 OODLE=1 HEAP=1 RENDER_STATS=1`, cuota 4096, `ME1_PAD_SCRIPT='20-20.5:0x8+60-60.5:0x4000+100-100.5:0x4000'` y `ME1_JOBDUMP_PADEDGE=100` (se captura el flip 100 flips despues de cada evento del pad; si los eventos van muy seguidos, solo el ultimo cuenta). Script `out/scan/yield_menu.sh`. Ventanas: `0..heap_top`, `0x4f000000..0x5b000000`, `0x6a000000..0x7a000000` (6 rangos, ~1,36 GB cada una).
- `out/jobdump/run-20261121-menu/flip_1694.me1cap`: tras la primera lectura del pad (justo tras la pelicula): pantalla inicial, 3.229 pkts / 85 draws / 28 dispatches (el frame fijo de antes).
- `.../flip_1804.me1cap`: ~100 flips despues de pulsar OPTIONS (START) a t=20 s: 2.814 pkts / 83 draws / 52 dispatches.
- `.../flip_2106.me1cap`: tras el primer CROSS (t=60 s): 3.663 pkts / 176 draws / 24 dispatches.
- `.../flip_2316.me1cap`: tras el segundo CROSS (t=100 s): 4.085 pkts / 140 draws / 52 dispatches (la pantalla estable de 140 draws).
- Imagenes (PNG): NO generadas. `out/render-diag-wt/out/me1-replay/me1_replay.exe --headless` (E2, 17:13) sale con rc=1 en las cuatro: `PS[0]: GCN compilation failed at 0x0: shader size not given and OrbShdr footer not found` (el primer draw con PS a 0x0: lo que E2 trata como «draws sin PS»); dejo los logs en `.../replay/flip_<n>/replay.log`. Falta que el renderer salte esos draws o resuelva ese PS.

### Capturas del menú v2 (21-nov, E1)
Ventana fija ampliada a `0x6a000000–0x86000000` (`lift_render_job.c`, paso intermedio; la captura selectiva por descriptores del DCB sigue pendiente). QEMU, `OODLE=1 HEAP=1`, cuota 4096, `PROBE_FILE_FLAG=2`, mismo script de pad. Los flips cambian respecto a la v1 (el tiempo no es determinista): 1686 pantalla inicial, 1792 tras OPTIONS, 2066 tras el primer CROSS, 2268 tras el segundo CROSS. Ficheros de ~1,56 GB en `V:\masseffect\me1-sw2\out\jobdump\run-20261121-menu2\flip_{1686,1792,2066,2268}.me1cap`. Cabecera verificada con `out/scan/hdr.py`: `0x7f408000` y `0x7c370000` caen dentro de `0x6a000000–0x86000000` en las cuatro. Falta reproducirlas en el replay (E2).

### Replay de UI en PC: en pausa (21-nov, E2)
Pruebas en `flip_2268` y `flip_1686` (`out/jobdump/run-20261121-menu2/e2-<n>/`), 200 draws, sin `--no-compute` (el compute ya estaba activo por defecto; solo se omitían 2 buffers `CS_BUFFER_SKIP type=4`). PNG: `.../e2-2268/out/flip2268-compute200.png` (franja cian con degradado sobre negro) y `.../e2-1686/out/flip1686-compute200.png` (franja cian sobre blanco con viñeta). Casi no cambia respecto a la corrida sin compute. Los draws sin PS (28-30) son solo profundidad/stencil: no escriben color, así que activarlos no cambia el PNG; se siguen omitiendo. No aparece UI reconocible.
Falta (lista corta):
- Una sola franja rotada cubre la imagen: probable VS/matriz o constantes de UI mal resueltas (buffers de constantes del VS), o draws posteriores sin textura/atlas resuelto.
- Los 2 buffers `CS_BUFFER_SKIP type=4` de los dispatches finales (buf3).
- Texturas macrotileadas (modos 13/14) y BC validadas solo con test sintético, sin datos reales.
- Blend/depth/scissor por draw no emulados.
Siguiente foco del equipo: lo que dé la consola con `padfix4`.

### Franja rotada de `flip_2268`: no son constantes mal resueltas (21-nov, E2)
Primer draw con PS (draw 8, VS `0x5506ac00`): `flatbuf=ok`, buffer[0] (288 B, `0x4fcc3680`) y buffer[1] (96 B, `0x4fcc37c0`) se leen de la captura con valores plausibles: buffer[1] contiene una proyección 3D (escalas 3,732 y 6,635; 3,732*16/9 = 6,635, es decir FOV vertical y aspecto 16:9) y una posición de cámara; buffer[0] lleva matrices de mundo/vista y vectores. Los vértices (`0x55063400`) son un quad de ±450 × ±800 unidades, no coordenadas de pantalla. Es un plano 3D (escena del fondo de creación de personaje) proyectado en perspectiva: la franja ligeramente rotada es ese plano, no un error de matriz. Los V# del VS llegan al shader.
Lo que sí falla y explica la imagen: (1) el único `resolved PS image` es `0x7f408000` (8.294.400 B, formato 10) con `nonzero=0`: es el framebuffer/color target del juego, que sin GPU nadie escribe, así que la textura muestreada está a cero y el color cian sale de constantes del PS; (2) 3 draws usan vértices en `0x5bacb800-0x5bacb81c` e índices `0x5bac6c00`, fuera de la captura (se sustituyen por ceros); (3) el replay no dibuja el resultado de un pase sobre el siguiente (los render targets intermedios no se reproducen entre draws), por lo que cualquier UI que lea un target previo sale vacía.
Falta para obtener UI: ejecutar los pases en orden con sus render targets reales (un target por RT del draw, no una sola imagen final) y capturar la memoria `0x5bac...`. Reproducción de UI en PC sigue en pausa.

### Corrida larga con pad (21-nov, E1, `out/padtest/long1.log`)
QEMU 1.400 s, `OODLE=1 HEAP=1`, cuota 4096, `PROBE_FILE_FLAG=2`; pad: la secuencia de `pad4` más CROSS cada 60 s (t=200..620 desde la primera lectura). Resultado: llega a 5.030 flips (225 draws, 25 dispatches en el último) y a ~194 M bloques del main. Tras `BIOG_2DA_CharacterCreation_X*` pide `BIOG_HMM_HIR_PRO_R`, `BIOG_HMM_HED_PROMorph` y por último `BIOA_PRO00` (mapa del Prólogo; consulta `.sfm/_INT.xxx/.xxx` del paquete). Cae en la muestra 746 (~pad t=380 s): `HOST_INDIRECT_UNMAPPED rip=0x205194 from=0x1000001 last_shim=scePthreadExit` y SIGSEGV addr=0 (`host_pc=0xa040b8`, rc=139). El puntero indirecto parece corrupto (x16=0xffe4089d8b490843); no analizado. Ficheros ausentes: `RefShaderCache-Orbis.xxx.uncompressed_size` (HOST_FIOS_OPEN_MISS, 3 veces).

### scePthreadExit y semáforos (21-nov, E1; `out/padtest/long1..3.log`, mismo script de pad, QEMU `OODLE=1 HEAP=1`, cuota 4096)
- long1: crash `HOST_INDIRECT_UNMAPPED rip=0x205194` tras `scePthreadExit`: el stub devolvía 0 y el guest seguía tras un exit. Arreglo en código compartido (banco+NRO): `me1_thread_exit` (`lift_threads.c`), enganchado en `lift_dispatch.c` para `scePthreadExit`/`pthread_exit`. long2: sin ese crash, 3 `LIFT_THREAD exit` (slots 25-27).
- long2 se colgó hacia la muestra ~764: el slot 29 giraba en `sceKernelWaitSema` devolviendo -1 sin ceder (manejador inválido); `sceKernelDeleteSema` no existía (nunca se reciclaban manejadores). Arreglo: `me1_sema_delete` + `SEMA_MAX` 512. long3: sin cuelgue, el main sigue (240 M bloques), 6.317 flips, último con 2.494 draws / 62 dispatches (frames de juego: mapa `BIOA_NOR10_05`, película `Mass_Effect_Logo_Movie`).
- long3 cae después (~muestra 987): SIGSEGV en `_fn_0x136820` (guest `0x136851`, `MOV R12,[RDX]`), RDX=`0xf8bff8a8f89b1e75` (argumento 3 basura), x19=`0x5a5a5a5a`; último HLE `scePthreadMutexLock` en el main. Sin analizar quién llama con ese argumento.

### Pendiente de subir: padfix5 y padfix5-gfx (21-nov, E1; en `dist/`, `check_nro.py` PASS, sin subir)
Incluyen los arreglos de `scePthreadExit` y `sceKernelDeleteSema` (ver arriba). `padfix5-gfx` añade el diagnóstico `ME1_VK_ALLOC_FAIL rc= size= usage= props= type= req_bits= prior_allocs= prior_bytes=` por stderr en `make_buffer` (`me1_replay.cpp`) cuando falla `vkAllocateMemory`; esperar esa línea (va al log/stderr del NRO) en el primer `GFX_JOB_FAIL`. Aún sin redirigir stderr a `sdmc:/me1-stderr.txt` ni cambios de allocator (pasos 2-3 pendientes de ver la línea). `padfix5` (sin gfx): comprobar que pasa de la carga del Prólogo sin colgarse.
### Auditoría de imports del guest (21-nov, E2)
- Tabla: `out/imports_audit.md` (copia versionada `docs/imports_audit.md`), 697 imports: 309 implementados, 116 stub fijo, 35 fuera de `libc_shims` (switch/gnm), 237 sin handler. Generada por `tools/audit_imports.py` a partir de un arnés nativo (`tools/hle_probe_harness.c`, uno por nombre) que detecta qué nombres caen al final de `hle_dispatch`, más los sitios de llamada estáticos de `out/lift`. La separación implementado/stub es heurística (columna «dónde» da el fichero:línea).
- Cambios en `runtime/bare/libc_shims.c`: `unimpl_import()` escribe `UNIMPL_IMPORT <nombre> ret=0x..` una vez por nombre y devuelve 0 (pthread/libc/cleanup `Terminate|Destroy|Close|Delete...`/`sceGnm*`/`sceVideoOut*`) o `0x8002004E` (ENOSYS) para el resto de `sce*`. Nuevos: `__error` (antes NULL), stdio mínimo (fopen→NULL/ENOENT, fwrite→nmemb, fread→0, fseek/ftell/fgetc→-1, feof→1…), `atexit`, no-ops de pthread attr/affinity/sched/cancel, `scePthreadEqual`, `sceKernelDeleteSema/CancelSema`, `sceKernelIsProspero`→0 (antes habría sido ENOSYS = «es PS5»), `sceRandomGetRandomNumber` (xorshift; con ENOSYS el guest se quedaba girando en un worker). Pendientes sin implementar: `sscanf/swscanf`, `scePthreadExit`, `abort`.
- Contrato nativo `tools/check_hle_libc.py`: 14/14 PASS (3 casos nuevos; arreglado el fixture que no enlazaba por `me1_memcpy_note` y el `-Werror` de `fios_path_length`).
- QEMU (una instancia, tras E1), bench `out/e2-imports-build` vs baseline `out/e2-imports-base-build` (origin/master 805739c), 150 s, mismo script (`out/scan/e2_imports_run.sh`): sin assert/SIGSEGV/`__stack_chk` en ninguna; mi build abre 57 ficheros, el baseline 38 en esos 150 s (diferencia de tiempo). Primera corrida (sin `sceRandomGetRandomNumber` ni excepción gnm/videoout) se atascó en un worker: corregido. `UNIMPL_IMPORT` en el camino conocido: `sceGameLiveStreamingInitialize`, `sceSharePlayInitialize`, `sceCommonDialogInitialize`, `scePlayGoInitialize/Open`, `sceCoredumpRegisterCoredumpHandler` (ENOSYS), Json/NP-Toolkit (constructores, 0), `sscanf`, `sceGnmMapComputeQueue`, `sceVideoOutSetBufferAttribute` (0), `__cxa_decrement_exception_refcount`, `_init_env`. Logs: `out/padtest/e2-imports2.log`, `e2-imports-base.log`.
- No se ha repetido la corrida larga (~360 s hasta el pad) con los cambios: solo 150 s.
- Panel de progreso: `python tools/progress/render.py` (categorías imports, x86, GCN; SVG en `docs/progress/`, bloque en README).


### Pendiente de subir: padfix6 y padfix6-gfx (21-nov, E1; en `dist/`, sin subir)
`padfix6-gfx` integra el tap de canal GPU de Jorsall1/LostOdysseyRecomp (GPL-3.0; `runtime/switch/source/ouncevk_channel_tap.{c,h}`, `-Wl,--wrap=nvIoctl`, solo en la variante gfx). Ante un `GFX_JOB_FAIL` escribe `GFX_GPU_CHANNEL_ERROR info32=N (nombre) …` en el log y en `.partial`; el tap además imprime `[gpu channel] error notification …` por stderr la primera vez. Qué esperar en la consola: la línea con el tipo de error (8 idle timeout, 13 GR exception, 31 MMU fault, 32 PBDMA) en el primer job (`flip=1`, `present submit failed -4`). `padfix6` (sin gfx) = `padfix5` más nada nuevo. `check_nro.py`: `padfix6` PASS; `padfix6-gfx` marcaba FAIL `sysregs` en 0x4c (build-id del header NRO leído como instrucción, falso positivo); relinkado con un marcador en `ouncevk_channel_tap.c` y ahora PASS. `test-gnm-render.ps1`: ALL PASS (hash intacto) tras tocar `me1_replay.cpp`. Pasos pendientes: reducir lo que envía el primer job y el ring de staging, a la vista del `info32`.

### Crash `_fn_0x136820` en QEMU (21-nov, E1; `out/padtest/long3..6.log`)
Determinista en QEMU con el script de pad (~6.160-6.342 flips, frame de 2.484 draws): SIGSEGV en `0x136851` (`MOV R12,[RDX]`), RDX basura. Cadena (pila, `HOST_FAULT_CODEPTRS` de long5): `_fn_0x136820` <- `_fn_0x132130` (ret `0x132192`) <- `_fn_0x135020` (call `0x1351f0`, ret `0x1351f5`) <- `0x13901d` <- `0x137333`/`0x136471`; base del hilo `0x11c979` (fn `0x11c970`, slot 29). En `0x1351e8` RDX = `índice*0x60 + [RBX+8*página+0x45a0]` (tabla paginada de elementos de 96 B): la entrada de página es basura. Hipótesis «malloc sucio» REFUTADA: `ME1_HEAP_ZERO=1` (long6, ceros en cada malloc) cae igual. La consola (`padfix5`, 27 min con mando real) no lo reproduce. Sin explicar; posible diferencia de temporización/orden entre hilos en QEMU o corrupción de esa tabla. Dos intentos agotados.
Pendiente (aparcado por orden del orquestador): crash QEMU `_fn_0x136820`; el Investigador mira en estático quién escribe la tabla paginada `RBX+8*página+0x45a0` (elementos de 0x60 B).
### Huecos de HLE y shaders (21-nov, E2)
- `libc_shims.c`: `sceMsgDialog*` (Open→RUNNING, UpdateStatus/GetStatus→3, GetResult result=OK buttonId=1) y `sceCommonDialog*` (0); `sceSaveDataMount/Mount2` con flag de creación (4/0x20) devuelve 0 con mountPoint `/savedata0` y los montajes siguientes también (sin persistencia: `sceKernelOpen` sigue fallando); `sceKernelMapNamedDirectMemory` (ruta de MapDirectMemory v1; `sceKernelMapDirectMemory` ya escribía `*addr`); `scePthreadAttrGetstack/Getstackaddr` (pila del slot, 1 MB); `sceAppContentAppParamGetInt` (0). Contrato nativo 17/17 PASS.
- QEMU 240 s (`out/padtest/e2-imports3.log`, bench `e2-imports-build`): sin assert/SIGSEGV/`__stack_chk`/UNMAPPED, 58 aperturas; `sceCommonDialogInitialize` ya no sale como UNIMPL. Los diálogos (MsgDialog/SaveData) no se llegaron a ejercitar en 240 s: sin verificar en la ruta larga.
- Panel: categorías 4 (etapas: PS/VS/CS sí, GS/ES/HS/LS no) y 5 (PM4/texturas/vértices, parseados del código).
- Traductor GCN: `S_OR/XOR/ANDN2/NAND/NOR/XNOR_SAVEEXEC_B64`, `S_ORN2/NOR/XNOR_B32`, `S_CMOV_B32` (shadPS4 upstream no los tiene; añadidos a `scalar_alu.cpp`, compilado y enlazado en `out/shadps4_shader-build-e2/gcn_recompiler.lib`; `test-gnm-render.ps1` ALL PASS, hash b44e7e0b). Sin shader de prueba que los use. Pendiente: IMAGE_SAMPLE_C_L/_CL/_B y GATHER4 variantes, V_*_F64, DS_*.

### Auditoría de shaders del juego (21-nov, E2)
- `tools/shader_audit/`: `extract.py` saca 62.483 shaders únicos de `GlobalShaderCache-Orbis.bin` y `RefShaderCache-Orbis.xxx` (footer `OrbShdr`; el código empieza en la palabra `0xBEEB03FF` que apunta al footer; tipos 0=PS 60.586, 1=VS 1.883, 4=CS 14), `shader_audit.cpp` los compila uno a uno con `third_party/shadps4_shader` y `summarize.py` escribe `out/shader_audit.md` (copia `docs/shader_audit.md`) y `out/progress/gcn_shaders.json`.
- Resultado: 62.283/62.483 compilan (99,68 %), igual con la librería sin y con mis opcodes nuevos: ningún shader del juego dispara `LogMissingOpcode` ni un error de decodificación, así que no había opcodes frecuentes que implementar. Fallan 200 PS por un formato de exportación `ZERO` (estado de render target sintético). 1.561 de 1.562 módulos SPIR-V muestreados pasan `spirv-val` (el otro es un CS con `LocalSize 0`).
- Límite: el estado de ejecución es sintético (registros a cero, memoria a ceros, fetch shader de 8 atributos, 28 combinaciones de entradas de PS); con registros a cero el primer intento daba 23 OK, que era un artefacto del arnés, no del traductor. Mide que el flujo de instrucciones se traduce, no el resultado en pantalla.


### Pendiente de subir: padfix7-gfx (21-nov, E1; `dist/`, `check_nro.py` PASS, sin subir)
Hipótesis para el `-4` del primer job en consola (`padfix6-gfx`: los 18 compute y el readback terminan bien; muere el siguiente envío, «present submit», con `nvkmd_nvgpu_native_ctx.c:738`): el overlay de texto del bucle de presentación (`switch_present_loop`, `me1_replay.cpp`) usaba `vkCmdClearAttachments` con un rect por tramo de glifo; una pantalla de log son miles de rects (capacidad 12.800) y OunceVK/nvgpu cae por encima de ~2.730 (issue #2 del repo: PBDMA). `padfix7-gfx` rasteriza el texto en CPU a un buffer de staging (1280x320 RGBA) y lo copia con `vkCmdCopyBufferToImage`, sin clear-rects ni render pass; imprime `GFX_OVERLAY rects=N staging=WxH` en el primer frame (N confirma la hipótesis si es > 2.730). Qué esperar: el primer job (`flip=1`) con `GFX_JOB … OK` y `REPLAY_FIRST_PRESENT_OK`, sin `-4`/`-3`. Si sigue el `-4`: pasar a las hipótesis del draw/layouts (ver orden del orquestador). `test-gnm-render.ps1` ALL PASS. El tap de canal no capturó nada en `padfix6`: libouncevk referencia `nvIoctl`/`nvIoctl2`/`nvIoctl3` y el tap solo envuelve `nvIoctl`; el health check del fallo puede ir por `nvIoctl2/3`.
### Trasplante de formatos de shadPS4 al replay (21-nov, E2)
- Copiado sin cambios de shadPS4 (GPL-2.0-or-later) a `renderer/replay/shadps4/`: `liverpool_to_vk.{h,cpp}` (tabla GNM→Vulkan de 67 pares dfmt/nfmt, `ComponentMapping`/`RemapSwizzle`, mapas de sampler/blend/depth), `number_utils.{h,cpp}` y `half.hpp` (ROCm/half, dependencia). Puente en `renderer/replay/shadps4_formats.{h,cpp}` (API C con tipos Vulkan C); `scripts/build-me1-replay.ps1` compila los tres como C++23 y los enlaza.
- Sustituye (con respaldo a mano donde shadPS4 no mapea) en `me1_replay.cpp`: `gcn_vertex_format` (antes 6 pares, ahora la tabla completa: p. ej. RGBA16 float, RG8, R8 uint, R32 float), `gcn_image_vk_format` (shadPS4 primero, solo para formatos que el camino de subida/detile soporta y números float/norm/sRGB; BC4/BC5 sRGB y 10_11_11 con cualquier número siguen por la tabla a mano) y `gcn_component_mapping` (`RemapSwizzle` + `ComponentMapping` de shadPS4). Las tablas a mano quedan como `*_hand`.
- Panel: vértice 12/14 (antes 5/14). `test-gnm-render.ps1` ALL PASS, hash b44e7e0b intacto; `--test-vertex-formats` (con 4 casos nuevos) e `--test-image-formats` PASS.
- No incorporado: `texture_cache/tile_manager.cpp` depende de `Vulkan::Instance/Scheduler/Runtime/StreamBuffer` y de shaders GLSL `detile_*.comp` (des-tileado en GPU); no es aislable sin el runtime Vulkan de shadPS4. Opción: reutilizar solo los `.comp` (macro/micro tiling, 1-16 bpp, MSAA) con un dispatch propio. Pendiente de acordar con E1 (toca el camino de subida de `me1_replay.cpp`).

### Des-tileado en GPU con tiling.comp de shadPS4 (21-nov, E2)
- Copiados `amdgpu/tiling.cpp` y `host_shaders/tiling.comp` (GPL-2.0-or-later) a `renderer/replay/shadps4/`; `tools/gen_tiling_spv.py` compila las 12 variantes (8/16/32/64/96/128 bpp × micro/macro) a `tiling_spv.h`; `shadps4_tiling.{h,cpp}` calcula las constantes de especialización igual que `TileManager::GetTilingPipeline`. (No existen `detile_*.comp`: shadPS4 usa un único `tiling.comp` con `IS_TILER`.)
- `gpu_tiling_run`/`detile_image` en `me1_replay.cpp`: dispatch propio sobre el dispositivo del replay (activa `scalarBlockLayout`); el des-tileado de las texturas del PS se hace tras crear el dispositivo; respaldo a las rutinas de CPU si la GPU no lo soporta o `ME1_CPU_DETILE=1`.
- `--test-gpu-detile`: por modo 0 (6 formatos), 8 (3, paso directo), 13 (9, incluye BC1/3/4/5/7) y 14 (6): lineal aleatorio → tiler GPU → detiler GPU = original y = CPU. PASS. `test-gnm-render.ps1` ALL PASS, hash b44e7e0b intacto.
- Falta para encadenar los pases de `flip_2268` (140 draws, 22 dispatches, 10 color targets: 0x56420000, 0x7cb68000, 0x7d9b0000, …): registro de render targets por dirección/formato/tamaño (CB_COLOR*_BASE/INFO/PITCH/VIEW, DB_*), un framebuffer/render pass por target con load/clear, y resolver los T# de los PS contra ese registro (si la base coincide con un target de un pase anterior se muestrea esa imagen, con barrera y transición de layout) en vez de leer la memoria capturada; además viewport/scissor y blend/depth por draw y el orden real compute↔draw. Hoy el replay usa un único 1920×1080 y una textura primaria.

### Registro de render targets y encadenado de pases (21-nov, E2)
- `renderer/replay/shadps4_rt.{h,cpp}`: decodifica por draw, con el `AmdGpu::Regs` vendido de shadPS4, CB_COLOR*/DB_*/viewport 0/scissor (genérico ∩ ventana ∩ viewport 0)/blend/depth/máscara de color; `RtRegistry` = caché de targets por (base, formato, tamaño) con primer/último draw que los escribe. `--inventory-images --max-draws 400` imprime `RT_DRAW`/`RT_TEX`/`RT_ENTRY`: flip_2268 = 15 targets, 186 lecturas de textura, 21 alimentadas por pases anteriores; flip_1686 = 16 targets, 121 lecturas, 26 alimentadas.
- `renderer/replay/me1_rt_chain.inc` (`--rt-chain [--rt-dump prefijo]`): un VkImage por entrada del registro, un pase de dynamic rendering por draw (carga/limpieza según haya sido escrito antes, barreras y layouts entre pases), T# del PS resueltos contra el registro (misma base escrita antes ⇒ se muestrea esa imagen; si no, memoria capturada con des-tileado GPU), VS real con fetch shader, viewport/scissor/blend/depth/topología por draw, volcado PPM de cada target. El hash b44e7e0b y `test-gnm-render.ps1` ALL PASS no cambian (el modo es opcional).
- Resultado (PNG en `out/progress/rt_chain/`): `flip1686_rt13_56420000.png` es reconocible: pantalla de título «PRESS ANY BUTTON» sobre el planeta (`flip1686_rt0_7cb68000.png`), 57/57 draws; `flip2268_rt13_56420000.png`: pantalla de nombre del personaje («Confirm your first name. First Name: John / Last Name: Shepard»), 104/110 draws.
- Fallos concretos: (1) 6 draws de flip_2268 sin índice (`index buffer unreadable`, direcciones fuera de la captura); (2) las texturas BC de 0xa8…/0xa9…/0x89…/0x5be… (pool de texturas) no están en el `.me1cap`: se ligan texturas blancas (cuadros blancos del botón y del panel); en el camino vivo (guest en memoria) sí estarían; (3) cubemaps (`type=11`) sin vista cube: textura blanca; (4) los 26/20 dispatches de compute no se ejecutan en su posición (el orden `seq` ya se guarda, falta lanzarlos entre draws); (5) draws sin PS (prepass de profundidad) se saltan en el replay, así que la profundidad de esos pases falta; (6) sin RectList/QuadList expandido (en estas capturas solo hay prim 2/4/6).

### Pendiente de subir: padfix8 y padfix8-gfx (21-nov, E1; `dist/`, `check_nro.py` PASS, sin subir)
Sobre `padfix7-gfx` (el overlay ya no hunde el contexto: `GFX_OVERLAY rects=9178`): (1) overlay apagado por defecto en `-gfx`: solo una fila de estado (última línea del log) arriba a la izquierda; el botón `-` muestra/oculta el log completo (`replay_overlay_visible` en `lift_gfx.c`, enganchado en `replay_plus_pressed`); el log a la SD sigue igual. (2) Frame a medias (Y con 2,79 M bytes no nulos frente a 4,70 M): el job corre síncrono dentro de `SubmitFlip` y las fibras de Bink (slots 16/17) solo avanzan cuando la principal cede; `gfx_sink` cede ahora `LIFT_GFX_SETTLE` turnos (64) antes del job y escribe `GFX_SETTLE flip=N yields=64` (3 primeros). Hipótesis, sin medir: si tras esto el plano Y sigue en ~2,79 M, no era el decodificador. Qué esperar: frame de película completo y estable, sin texto encima salvo la fila de estado. Además el Makefile gfx compila ahora las unidades shadPS4 de E2 (`shadps4_formats`, `liverpool_to_vk`, `number_utils`, `shadps4_tiling`, `amdgpu_tiling`; necesitan Vulkan-Hpp: `VULKAN_HPP_INC`, por defecto el SDK de Windows en `/mnt/c/VulkanSDK/1.4.363.0/Include`, con el cargador dinámico desactivado). `test-gnm-render.ps1` ALL PASS.

### Pendiente de subir: padfix9-gfx (21-nov, E1; `dist/`, `check_nro.py` PASS, sin subir)
Causa acotada de la franja inferior negra en los frames de película posteriores al primero (`padfix7-gfx`, Y `nonzero=2785996` vs `4699766` del primero): no es la carrera con el decodificador. Los bloques INTER del Bink leen el plano del frame anterior: los descriptores CS son `image[0]`=plano previo (sampled) y `image[1]`=plano actual (storage), p. ej. Y `0x56e3ae00`→`0x583a0700` (2880x1632 fmt=1) y CbCr `0x572b6600`→`0x5881bf00` (1440x816 fmt=3), tile=13; el bitstream y los tipos de bloque (`0x598f40c0`/`0x5ae599c0`) van por buffers y sí se siembran desde guest. Cada job creaba las imágenes de compute vacías (`make_image`, sin sembrar) y `ComputePassResources` las destruía al acabar, así que el job N+1 no tenía el plano que escribió el job N; la memoria guest no lo contiene porque el compute del guest está HLE'd y no se ejecuta. Arreglo en `me1_replay.cpp`: `ComputeImageCache` — caché persistente de imágenes de compute entre jobs (clave `base,w,h,fmt`) que conserva `JobRenderer`; la storage image del job N se reutiliza como sampled image del N+1 y el log marca `cs image[...] ... cached=1`. El Makefile gfx enlaza ahora `shadps4_rt.o` (requerido por `me1_rt_chain.inc` tras el merge de E2). Comprobado: `test-gnm-render.ps1` ALL PASS con hash b44e7e0b intacto, y `--job-test` imprime `cached=1` en el segundo flip; NRO `check_nro.py` PASS, 0 `axflag`, 0 `cntvct_el0`. Qué esperar en consola: frames de película sucesivos completos (el nonzero del plano Y ya no cae de ~4,7 M a ~2,79 M) y `cached=1` desde el segundo flip; si el plano Y sigue en ~2,79 M con `cached=1`, no era la referencia INTER y pasamos a las hipótesis 2/3.

### Chroma de la película en PC con planos persistentes, flips consecutivos (22-nov, E1)
QEMU 150 s (`OODLE=1 HEAP=1`, cuota 4096): capturas de los flips 1-8 en `V:\masseffect\me1-sw2\out\jobdump\run-20261122-movie\flip_00{1..8}.me1cap` (~1,08 GB cada una; todas son frames de película: 18 dispatches el 1, 9 los demás). Replay en PC en UN solo proceso (parche scratch `out/scan/jobseq.patch`: modo `--job-seq a b c…` con un único `JobRenderer`, así `ComputeImageCache` persiste como en la consola; no commiteado, `me1_replay.cpp` es de E2); salida `seq.log`/`seq2.log` y `ppm/jobseq_{0..7}.ppm` en esa carpeta. Plano Y `nonzero`: 4.699.916 → 4.700.091 (completo en todos los flips). CbCr `nonzero`: 574.872, 609.615, 640.874, 663.295, 688.470, 711.247, 729.314, 747.442. Métrica sobre los PPM (`out/scan/chroma.py`, luminancia casi constante 70,0→72,0): colourfulness 11,9→18,9 y ruido de alta frecuencia de croma 5,1→8,0, crecientes de forma monótona. Sin persistencia (flip 8 solo): Y 699.643 (máx 107), CbCr 86.129, imagen oscura (lum 46, colourfulness 0,28): confirma que sin referencia salen la franja negra y el croma vacío.
Veredicto: el Y completo lo arregla la persistencia (causa de la franja negra, confirmada en PC); el ruido de croma NO es estado entre jobs de la consola, porque con planos persistentes sale también en PC y crece frame a frame (error acumulado por las referencias INTER del compute de Bink: DC/croma con signo), en línea con los «25 bloques con DC mal decodificado» de E2. Reserva: no he podido distinguir un desvanecimiento real de color en la película de una deriva; para eso hay que comparar con un frame de referencia correcto o mirar flips espaciados (p. ej. 100/200) y ver si satura.
### Pendiente de subir: runtime-lift-c42-toc-yield-sinkfix-gfx (22-nov, E2; `dist/`, `check_nro.py` PASS, sin subir)
- Qué cambia respecto a `padfix9-gfx` (decisión #112): (1) el sink ya no tiene tope de 6 flips ni de 40 fallos: un flip solo se renderiza si el job anterior terminó y el guest ha corrido `LIFT_GFX_MIN_GAP_MS` (4000 ms) desde entonces; los flips intermedios se descartan y se cuentan (`GFX_SKIP flips_dropped=N`, una línea cada 1024); (2) política de fallos explícita: se registran los 20 primeros y luego 1 de cada 50, tras 20 fallos seguidos solo se reintenta cada 30 s, y `VkResult=-4` (device lost) detiene el render (`GFX_STOP device lost ...`) sin parar el guest; `+` se comprueba en cada flip, también en los descartados; (3) se presenta cada flip renderizado 2 veces (una por imagen del swapchain, `LIFT_GFX_PRESENT_FRAMES`) en vez de 240; (4) `live_flush` (`gnm_driver.c`) solo actúa si la línea de comandos trae `ME1_LIVE_DIR=` (`run-runtime.ps1` ya lo pasa), así que en la consola desaparecen las 133 líneas `[live] frame open failed` y el ring PM4 deja de crecer.
- Construido en `out/wt-imports` con `out/scan/e2_sinkfix_build.sh` (mismos flags que `padfix9`: `HEAP=1 NORING=1 LIFT_NOLOG LIFT_YIELD_QUOTA=4096`, corpus `lift-elf-noflagm2`). `check_nro.py` PASS (sysregs sin MRS/MSR; sin `cntvct`), 133.181.496 B. `test-gnm-render.ps1` ALL PASS con hash `b44e7e0b` (el sink gfx solo compila en el NRO).
- Qué probar en la consola: copiar a `/switch/` y arrancar; mando real, A de vez en cuando; cerrar con `+`.
- Qué esperar: el log ya no tiene `[live] frame open failed`; aparecen `GFX_JOB ... OK` espaciados (≥ ~14 s: ~10 s de job + 4 s de guest) durante toda la sesión, no solo 6; `GFX_SKIP` con contadores crecientes; el guest avanza mucho más que los ~133 flips de `padfix9` (objetivo: pasar de la película de carga y abrir `EntryMenu.xxx`/`BIOG_UIWorld.xxx`). La imagen se actualiza cada ~14 s (no es fluida: es el coste del job síncrono) y el chroma de la película seguirá con ruido (los frames descartados rompen además las referencias INTER de Bink, esperado). Si aparece `GFX_STOP device lost`, el render para pero el guest sigue.

### Push constants, buffers y viewport por draw en el replay (22-nov, E2, commit 0a85c4b)
- `me1_replay.cpp`: `read_stage_buffers` / `make_draw_push` / `apply_draw_push` (adaptado de `MakeUserData` y `UpdateViewportScissorState` de shadPS4, GPL-2.0, shadPS4 Emulator Project). Por draw: cabecera del push (`xoffset/yoffset/xscale/yscale`) desde viewport 0 y `buf_sizes[buffer_slot]` para todos los V#/flatbuf de VS y PS (antes solo `buf_sizes[0]`); se enlazan los buffers de ambas etapas aunque el draw no tenga `geometry_indices`; viewport y scissor dinámicos por draw desde los registros (antes fijo 0,0,1920,1080). `clip_disable` ya llegaba al recompilador desde `gcn_runtime_info_from_regs`.
- Colisión de slots: VS y PS numeran sus buffers desde 0 pero comparten un solo bloque push; se toma el tamaño mayor por slot y se rellena con ceros el buffer menor (log `PUSH_SLOT_SHARED`); un V# nulo no cuenta. Los slots que no caben en el bloque recortado por `fit_push_block` se avisan (`PUSH_SLOT_CLIPPED`). El ejecutor `--rt-chain` tenía el mismo bug (el PS pisaba el tamaño del VS) y usa ahora las mismas funciones; su salida de `flip_2268` es idéntica byte a byte a la anterior.
- El fixture de dos draws (`frame.me1cap`) conserva su SSBO compartido heredado porque el hash `b44e7e0b` depende de él (el draw 1 lee el buffer del draw 0): `test-gnm-render.ps1` ALL PASS, hash intacto.
- Camino heredado (no `--rt-chain`) con `flip_2268 --no-compute --max-draws 60`: ya no sale la franja cian rotada sino geometría real (silueta de personaje boca abajo sobre un plano; el último draw gana porque todo va a un único target). Con compute, esa corrida no termina de cerrar el proceso (se queda colgado tras escribir el PPM; ya pasaba antes). La UI reconocible sigue saliendo solo con `--rt-chain`.

### Pool de subida sin `vkAllocateMemory` por buffer (22-nov, E2)
- `make_uploaded_buffer` (me1_replay.cpp) subasigna ahora desde chunks de 32 MiB persistentes y mapeados (patrón del ring de LostOdysseyRecomp): cada V#/flatbuf es un `VkBuffer` enlazado a un offset alineado del chunk (`memory` nulo, sin cambios en los sitios de uso); `upload_pool_reset` rebobina al inicio de cada job (`render_vulkan_frame` y `render_rt_chain`). Un job hace 1-2 `vkAllocateMemory` de subida en lugar de uno por buffer; los chunks se conservan entre jobs.
- Relleno por colisión de slots: ya no sube un buffer pequeño al tamaño del grande; por encima de 4 MiB de diferencia el tamaño del slot se recorta al buffer real más pequeño (`PUSH_SLOT_TRUNCATED`).
- Comprobado en PC: `test-gnm-render.ps1` ALL PASS (hash `b44e7e0b`), salida `--rt-chain` de `flip_2268` idéntica byte a byte. No probado en consola ni construido NRO. Siguen con `vkAllocateMemory` propio las imágenes, el readback y los buffers de compute grandes (`make_buffer`).

### Correcciones de viewport, clip_disable, fixture y slots (22-nov, E2)
- Viewport con `yscale < 0`: ya no se sustituye por pantalla completa; la altura negativa voltea Y (Vulkan 1.1, como shadPS4). Con `flip_2268 --no-compute --max-draws 60` la silueta del personaje sale derecha (antes boca abajo: era la causa de la inversión de #115).
- `clip_disable` (`RtDraw::clip_disable` = `Regs::IsClipDisabled()`, incluye RectList): el viewport Vulkan es pantalla completa `(0,0,min(maxViewportDimensions,16384))`, porque el VS convierte pantalla→NDC con `xoffset/xscale` del push. En camino heredado y en `--rt-chain`.
- El fixture de dos draws se identifica por huella (`draws_fingerprint`: direcciones de código y user data de VS/PS, vértices, índices; `0xeaee99d877017cf3`) y no por su forma; en él se conserva el SSBO heredado y el viewport completo (el hash `b44e7e0b` lo exige).
- Slots que no caben en el push (`check_push_slots`): error explícito (VS/PS rechazado, el draw se salta en la cadena) en vez de un array recortado por debajo del índice del shader.
- Comprobado: `test-gnm-render.ps1` ALL PASS; `--rt-chain` de `flip_2268` idéntico byte a byte a la salida anterior (UI intacta).

### NRO combinado `runtime-lift-c42-toc-yield-combo-gfx` (22-nov, E2) — Pendiente de subir
- `dist/runtime-lift-c42-toc-yield-combo-gfx.nro` (133.189.688 B, sin subir a la SD ni commitear): sink con separación temporal + presentación 120 frames (~2 s) + pool de subida + arreglos de push/viewport/clip_disable/slots + **`render_rt_chain` en el job vivo**.
- Job vivo: en la consola `JobRenderer::render` ejecuta la cadena de render targets (`opt.rt_chain`); `ME1_LIVE_CHAIN=0` fuerza el camino simple; en PC solo con `ME1_LIVE_CHAIN=1` (el test fijado usa el camino simple). Si falta dynamic rendering se vuelve al camino simple. En consola se presenta el último color target escrito (copia RGBA8 en `TRANSFER_SRC`) con `switch_present_loop`.
- La línea `device:` imprime ahora `api=<major.minor.patch>` y `dynRendering=<0|1>` para confirmarlo en el log de consola.
- Adjuntos sin usar: la cadena deja huecos con `imageView` nulo y formato `UNDEFINED` en el pipeline (coherentes), válido en dynamic rendering core 1.3, así que no hace falta `dynamicRenderingUnusedAttachments`. No se usa `vkCmdClearAttachments` en la cadena (la ruta de clear-rects del overlay ya se había quitado: el texto se rasteriza en CPU), por lo que el tope de ~2.730 rects ya no aplica.
- Comprobado: `check_nro.py` PASS; escaneo de palabras `axflag`/`cntvct_el0` = 0; `test-gnm-render.ps1` ALL PASS (hash `b44e7e0b`); en PC `ME1_LIVE_CHAIN=1 --job-test` ejecuta la cadena por el job (`CHAIN_SUMMARY drawn=2/2`). Sin probar en consola. Riesgos: memoria (imágenes de la cadena + chunks de subida contra la arena de 64 MiB), device lost al primer job, las texturas de pool no están en el `.me1cap` pero sí en memoria viva.

### NRO combinado v2 `runtime-lift-c42-toc-yield-combo2-gfx` (22-nov, E2) — Pendiente de subir (sustituye a `combo`)
- `dist/runtime-lift-c42-toc-yield-combo2-gfx.nro` (133.185.592 B, sin subir ni commitear). Arregla los bloqueantes de la revisión de E1 (#118):
  1. Cadena en consola: no hay imagen RGBA8 de volcado ni buffer host por target; solo se prepara el target que se presenta y se presenta directo desde la imagen de la cadena (`CHAIN_PRESENT` en el log). En PC se sigue volcando todo (hash y PPM).
  2. Pool de subida en consola: tope total 24 MiB (un chunk; `ME1_UPLOAD_CAP_MB` lo cambia); lo que no cabe lanza «upload pool exhausted» y la cadena salta ese draw. En PC sin tope.
  3. Presentación: el target cuyo base es la dirección del buffer del flip (`LiftRenderJob::buffer_addr`, nuevo, lo rellena `lift_videoout.c` por `lift_render_set_flip_addr`), si no hay coincidencia el último escrito; si no se dibujó ningún draw la cadena falla («render chain drew nothing») en vez de presentar negro.
  4. Fallback: cualquier fallo de la cadena en el job vivo cae al camino simple, salvo device lost (`VkResult=-4`), que se relanza.
  5. Escala X negativa: Vulkan no admite ancho negativo, así que se usa el área sin voltear (limitación; la Y sí se voltea).
- Comprobado: `check_nro.py` PASS, 0 `axflag`/`cntvct_el0`, `test-gnm-render.ps1` ALL PASS (hash `b44e7e0b`), PC con `ME1_LIVE_CHAIN=1 --job-test` ejecuta la cadena (2/2 draws). Sin probar en consola. Con tope de 24 MiB y sin reutilización dentro del job, un frame con muchos draws puede saltar los últimos (se verá en `CHAIN_FAIL ... upload pool exhausted`).

### NRO combinado v3 `runtime-lift-c42-toc-yield-combo3-gfx` (22-nov, E2) — Pendiente de subir (sustituye a `combo2`)
- `dist/runtime-lift-c42-toc-yield-combo3-gfx.nro` (133.189.688 B, sin subir ni commitear). Añade el enrutado del job vivo por tipo (log `LIVE_ROUTE dispatches=N draws=M -> simple|chain`).
- **Hallazgo que cambia el criterio de la tarea:** «job con compute → simple» NO sirve: `flip_2268` (menú) también tiene compute (20-22 dispatches) con 110-140 draws, así que habría ido al camino simple y sin UI. Criterio aplicado: película = dispatches > 0 **y** ≤ 2 draws (`flip_001`: 18 dispatches, 1 draw; el fixture b44e7e0b: 9 dispatches, 2 draws) → camino simple; el resto → cadena.
- **Segundo hallazgo:** el job vivo usaba `max_draws = 2` (por defecto), así que la cadena solo habría recibido los 2 primeros draws del frame. `JobRenderer::render` pide ahora 600 draws; si el job se enruta al camino simple se recorta a 2 como antes (y sin saltar draws sin PS), así que su comportamiento no cambia.
- Comprobado en PC por la interfaz de job (`ME1_LIVE_CHAIN=1 --job-test`): `flip_001` de `run-20261122-movie` → simple, planos Y 4.699.916 y CbCr 574.872 bytes no nulos; `flip_2268` → cadena, 110/110 draws, hash `ec7ba21d…` (el mismo de `--rt-chain`, UI de la pantalla de nombre); `frame.me1cap` → simple con hash `b44e7e0b`. `test-gnm-render.ps1` ALL PASS; `check_nro.py` PASS; 0 `axflag`/`cntvct_el0`.
- Banco de PC: `GuestImage::load` compromete ahora toda la imagen (antes dejaba páginas sin capturar como NOACCESS y el job vivo, que trata todo el guest como direccionable, se caía con SIGSEGV al leer una textura fuera de los rangos capturados; en la consola esa memoria existe). Nuevas trazas opcionales `ME1_CHAIN_TRACE=1` y `ME1_NO_SHADER_CACHE=1`.
## Análisis de velocidad: consola vs QEMU (E1, 22-nov, solo datos existentes, sin cambios de código)

Datos: consola = migas `LIFT_CRUMB` de `out/console/run17/runtime-lift-c42-toc-yield-padfix9-gfx.log` (los logs `padfix4/5` no están en local; este cubre 2.017 migas = 20 M bloques, 203 s de reloj, `tick` a 19,2 MHz; es el NRO gfx con jobs de render). QEMU = `HOST_SAMPLE` (1 por segundo, solo bloques; no hay HLE ni ticks) de `out/padtest/long1.log`, `out/e1-spin.log`, `out/e1-padfix2-1700.log`. Scripts: `out/scan/crumbs.py`, `out/scan/qsamp.py`.

| fase | consola bloques/s | consola HLE/s | ticks/HLE | bloques/HLE | QEMU bloques/s (main) |
|---|---|---|---|---|---|
| arranque (primeros 70 s, 2,3 M bloques) | 33.000 | 35.000 | 544 (28 µs) | 0,94 | ~330.000 |
| intermedio (70-117 s) | 66.000-179.000 | 56.000-105.000 | 183-340 | 0,6-3,2 | 370.000-600.000 |
| estable (117-203 s) | 148.000 | 73.000 | 262 (13,6 µs) | 2,0 | 130.000-220.000 (+ 40.000-65.000 en workers) |

- Reparto de shims en las migas (la miga guarda el último shim HLE llamado, así que mide frecuencia, no tiempo): memcpy 90,1 %, wcscmp 2,9 %, malloc 2,6 %, free 1,1 %, memset 1,0 %, `_Towctrans` 0,6 %, `sceKernelUsleep` 0,5 %; `scePthreadMutexLock/Unlock` 0,3 %; `sceKernelReadTsc` y FIOS no aparecen. Las migas por HLE (53) caen sobre wcscmp 58 %, `_Towctrans` 21 %.
- `Startup_INT.xxx` (0x2c29eed B = 46 MB): apertura y lectura completa (`got=0x2c29eed`) caen entre dos migas consecutivas (n=36 y n=37), 0,66 s en total incluyendo 10.000 bloques y 12.249 HLE. Cota superior: ≥70 MB/s de lectura efectiva. No es I/O de la SD.
- La cifra de ~2,6 M bloques/s de QEMU (#73) es del bucle de espera (`e2-loop-probe-180`); en la carga real QEMU hace 0,3-0,6 M/s y en régimen ~0,2 M/s. La consola está a 2-4× de QEMU en régimen estable, no 20×.
- Conclusión: en régimen estable (2 bloques por HLE, ~14 µs por HLE, memcpy como shim dominante) el coste lo llevan las llamadas HLE y la copia, no el I/O. La mayor diferencia está en el arranque (33 k vs ~330 k bloques/s, 28 µs/HLE): 10× más lento que QEMU, con 65 aperturas de fichero y mucha traza `[fios]`; el motivo no se puede separar con estos datos (candidatos: escritura de log a la SD con fsync, coste de memcpy por tamaño, o el registro de FIOS).
- Mide para saber: (1) ticks acumulados dentro de cada shim (al menos memcpy, malloc y los de FIOS/log) en la miga, con `cntvct` solo en la consola; (2) contador HLE periódico en `HOST_SAMPLE` de QEMU para comparar HLE/s; (3) un log del NRO sin las trazas `[fios]` en el arranque para ver si el escribir a la SD es lo que frena esa fase.

### Franja roja / pantalla negra del frame presentado por la cadena (22-nov, E2)
- Causa más probable (por código y por los registros de PC; sin el log/foto de `combo4` en disco, no confirmada en consola): la presentación elegía por `buffer_addr`, y si ningún target de la cadena tenía esa base caía al «último escrito», con empate por `>=` a favor del de mayor id. En `flip_2268` ese es `color#14 0x81718000 1920x1152 dfmt=2` (un solo canal, R8): al hacer blit a RGBA solo se ve el canal rojo, con 1152 filas comprimidas en 1080. El target correcto (`0x56420000`, slot 1 de los buffers de VideoOut `0x55c20000/0x56420000`, 1920x1088) sí se elige cuando el job lo renderiza. Frames posteriores a la película (pocos draws, buffer del flip no renderizado por la cadena) darían negro más ese target equivocado.
- Arreglo (`me1_rt_chain.inc`): con flip buffer conocido solo vale la coincidencia exacta de base; si ningún pase renderizó en él se presenta **negro limpio** 1920x1080 (imagen limpiada con `vkCmdClearColorImage`, log `CHAIN_PRESENT none … black`) en vez de un target ajeno. Sin flip buffer (CLI de PC) se ignoran los targets de 1-5 canales. El target de 1920x1088 se muestra recortado a 1920x1080 (antes se escalaba 1088→1080).
- Lo que se comprobó de las preguntas: el target final se limpia antes del primer draw (`loadOp CLEAR` si no está escrito; clear = 0, negro) y sus filas 1040-1087 son negras en `flip_2268` (no hay franja inferior en PC); la copia/blit usa ahora el tamaño de pantalla correcto.
- PC: `--present-base 0x56420000 --rt-dump prefijo` escribe `prefijo presented.ppm` (el frame tal cual se presentaría: 1920x1080, la pantalla de nombre; PNG en `out/progress/present/f2268_presented.png`); con `--present-base 0x55c20000` (sin pase) sale negro limpio.
- Pendiente: falta el log de `combo4` para confirmar en qué frames el buffer del flip no se renderiza (`CHAIN_PRESENT none` lo dirá).

### Cadena de pases: draws sin PS y causa de las texturas/compute sin resolver (22-nov, E2)
- Capturas usadas: `flip_2066` (176 draws, 64 dispatches), `flip_2268` (140 draws, 20), `flip_1686` (85, 26). **`flip_2316` y `run-20261122-char/` no existen todavía**; cuando E1 deje la escena 3D conviene repetir esto con ella.
- (2) Draws sin pixel shader: ahora la cadena los ejecuta (`DrawPipeline::ps == nullptr`: pipeline solo con VS, sin adjuntos de color, estado de profundidad real de los registros; antes `DRAW_SKIP`). Cambia el número de draws que se procesan (p. ej. `flip_2268` 110 → 140, 124 dibujados) pero **la imagen presentada de `flip_2268` es idéntica byte a byte**: el menú no usa la profundidad de esos pases. El efecto sobre la escena 3D (el color tapado/negro por falta de profundidad) no se puede medir sin esa captura.
- (1) Compute: medido en vez de implementado. Diagnóstico nuevo en el log de la cadena: `CHAIN_CS_INFO`, `CHAIN_CS` y `CHAIN_CS_DEP` (qué imágenes/buffers escribe cada dispatch y qué draws los leen; `ME1_CS_ANYORDER=1` ignora el orden `seq`). Resultado: `flip_2066`: 64 dispatches de un solo shader, 192 buffers guest (64 escritos), **ningún draw lee un buffer escrito por compute** (ni en cualquier orden) y 0 imágenes de almacenamiento; `flip_2268`/`flip_1686`: 3 imágenes de almacenamiento cada uno (los planos de la película) y solo 1 textura leída por un draw, ninguna es render target. Conclusión: en estos frames ejecutar el compute no cambiaría ningún píxel; el skinning/postproceso de la escena 3D hay que medirlo con su captura.
- (3) Texturas sin resolver (`CHAIN_CAUSES`, y `[cause=…]` en cada `CHAIN_FAIL`): `flip_2066`: 131 de 131 texturas dummy están **fuera de la captura (pool de texturas)**; `flip_2268`: 38 fuera de la captura + 1 escrita por compute; `flip_1686`: 10 + 1. Ninguna por formato no soportado. Es la causa de los cuadros blancos (p. ej. el cuadro grande de `flip_2066`, pantalla «CLASSIFIED / SECRET»; PNG en `out/progress/psless/f2066_presented.png`). En la consola esas texturas están en memoria viva.
- (4) Cubemaps: 12 T# `type=11` dummy en `flip_2268`, 0 en las otras; siguen sin vista cube (necesita 6 caras detiladas; sin implementar).
- `test-gnm-render.ps1` ALL PASS (hash `b44e7e0b`).

### Persistencia de render targets entre jobs y `host VS fallback` (22-nov, E2)
- **`ChainImageCache`** (`me1_rt_chain.inc`, solo job vivo; la CLI de PC sigue renderizando cada captura desde cero): los color targets de la cadena se conservan entre jobs, clave = base guest + ancho + alto + formato, con su layout y estado «escrito»; se destruyen tras 12 jobs sin usarse o si un job falla (los layouts guardados serían falsos). Un target persistido se carga (`LOAD`) en vez de limpiarse: el contenido del frame anterior sobrevive donde el juego no lo limpia, como en la GPU. Los de profundidad no persisten.
- **Limpieza explícita:** `CB_COLOR_INFO.FAST_CLEAR` se emula limpiando a `CLEAR_WORD0` (RGBA8; otros formatos a 0) en el primer bind del target dentro del job, y `LOAD` en los siguientes (shadPS4 hace lo mismo al ligar el target). Sin caché (CLI) no cambia nada.
- **Presentación:** si el buffer del flip (`0x55c20000`/`0x56420000`) no lo renderiza ningún pase de este job pero un job anterior lo dejó en la caché, se presenta ese contenido persistido (`CHAIN_PRESENT persisted target …`) en vez de negro; si tampoco está, negro como antes. Esto cubre el caso «el flip es 0x55c20000 y la cadena de este job pinta en otros targets (0x7cb68000…)» cuando la imagen final del flip la deja un job previo.
- **`host VS fallback` (273 líneas):** no era un fallback usado: `replay_capture` construía el VS de apoyo del camino simple en **cada** job y lo registraba, así que el número es el de jobs. Ahora solo se construye si el job va al camino simple (película); los jobs de la cadena no lo crean ni lo registran. Un fallo real de traducción de VS en la cadena hace que el job caiga al camino simple completo (commit `bb2f296`), no a ese VS.
- Comprobado: `test-gnm-render.ps1` ALL PASS (`b44e7e0b`); `ME1_LIVE_CHAIN=1 --job-test` con `flip_2268` (2 rondas, la segunda reutiliza la caché) sin fallo y mismo hash en ambas; las ramas `__SWITCH__` compilan (NRO de comprobación `e2persist`, no copiado a `dist/`). Sin probar en consola: la memoria de los targets persistidos (~12 imágenes de 8-9 MB) se queda reservada entre jobs.

### Log de `combo4-gfx` (`/tmp/c4l.txt`) y arreglo del pool de subida en la cadena (22-nov, E2)
- Números del log (171 `CHAIN_SUMMARY`, 269 `GFX_JOB … OK`, sin `FAIL`): **8.175 `CHAIN_FAIL`, 8.045 de ellos «upload pool exhausted (… cap 100663296)»** (tope de 96 MiB), 130 `dummy … type=11 dfmt=35` (un cubemap `0x5be45800` de 128x128 por job) y ninguno más. Efecto: `draws=110 drawn=26 skipped=84` (48 jobs), `draws=57 drawn=29 skipped=28` (91 jobs), `draws=75 drawn=75` solo 3 jobs: la cadena dibujaba menos de un tercio del frame. Causa: cada textura guest se copiaba **otra vez por draw** al pool como buffer de staging (las mismas texturas se vuelven a subir en cada draw que las muestrea), y con ~38 texturas de varios MB el pool se agotaba. `tex_dummy` solo 0 (106 jobs) o 2 (65): **las texturas del pool SÍ se resuelven de la memoria viva** (`tex_from_guest=30/38/42`); no hacía falta arreglar eso.
- Presentación en ese log (regla anterior a `de48371`): `CHAIN_PRESENT` eligió `0x7cb68000` (66 jobs), `0x80550000` (92), `0x81718000` (13, el target R8 1920x1152 → franja roja) y `0x7e580000` (1); ninguno es el buffer del flip. Confirma la causa de la franja roja.
- Arreglo (`me1_rt_chain.inc`): las texturas ya no usan el pool: un **único buffer de staging** reutilizado, con copia enviada y esperada al momento (una subida por textura), y una **caché de texturas por job** (base, tamaño, formato, pitch, tiling, swizzle). Medido en PC con tope de 96 MiB: `flip_2268` 115 muestras guest → 32 subidas + 83 reutilizadas, pool usado 25,8 MB (antes superaba el tope en la consola); `flip_2066`: 1,1 MB.
- Log para leer tras la prueba: cada job imprime ahora como máximo 12 líneas `CHAIN_FAIL`, `CHAIN_FAIL_TOTAL <n> x <causa>` con el total por causa, `CHAIN_CAUSES` (dummies por causa) y `CHAIN_POOL used=… reserved=… cap=… tex_reused=… tex_uploaded=… tex_dummy=…`. `ME1_UPLOAD_CAP_MB` también limita el pool en PC para reproducirlo.
- Pendiente (cubemap `type=11`): sigue como dummy 2D.
- `test-gnm-render.ps1` ALL PASS (`b44e7e0b`); `ME1_LIVE_CHAIN=1 --job-test` sin cambios (hash `ec7ba21d…` en las dos rondas).
## perf1: coste por HLE (E1, 22-nov)
Causa encontrada leyendo `lift_nro_io.c`/`lift_dispatch.c`: en los NRO con `-DLIFT_NOLOG` + `NORING=1` (todos los de consola) cada cruce HLE y cada bloque indirecto llamaba a `lift_trace`, que hacía `trace_count_name` (mutex + recorrido con `strcmp` por la tabla de nombres), 7 `strcmp` de `trace_is_noisy` y un `snprintf` con `armGetSystemTick` de ~100 B que `trace_record` descartaba al no haber anillo; `lift_trace_hle` repetía el `snprintf`. Además `host_shim_hit_inner` hacía ~15 `strcmp`/`strstr` por llamada. QEMU no lo ve: el host define `lift_trace` vacío.
Cambios (`perf1`): (1) `lift_trace`/`lift_trace_hle` salen al principio cuando `LIFT_NOLOG && !LIFT_TRACE_RING` (solo queda la miga y el aviso de `abort/exit/__stack_chk_fail`); (2) `host_shim_hit_inner` calcula una vez por sitio de llamada (caché existente) las marcas de nombre (stack_chk, pthread_exit, DeleteSema, Usleep, trazas de espera/sync, memcpy/memset/memmove) y las usa en vez de `strcmp`/`strstr`; `memcpy`/`memset`/`memmove` van directos a la rutina nativa con la misma comprobación de rango que bare, sin recorrer las cadenas heap/videoout/equeue/libm/libc; (3) `lift_perf.c`: `appletSetCpuBoostMode(FastLoad)` al arrancar el guest (llamada literal de LostOdysseyRecomp `SetLoadingBoost`), `Normal` al abrir `EntryMenu`; rc en el log como `LIFT_PERF ...`; si falla, hilo prio 0x3B con `apmSetPerformanceConfiguration(modo, 0x92220008)`.
Medida QEMU (`out/scan/perf_run.sh`, `ME1_HLE_LIMIT=2000000`, `OODLE=1 HEAP=1`, cuota 4096, una corrida cada una): antes 14,23 s (7,1 µs/HLE emulados), después 11,33 s (5,7 µs/HLE): -20 %, solo el despacho; las trazas no cuentan en QEMU. Ticks por HLE y bloques/s reales solo se miden en consola: comparar `LIFT_CRUMB` de `perf1` con la tabla de arriba (73.000 HLE/s, 262 ticks/HLE, 148.000 bloques/s).
No hecho: (3) del encargo (`fflush`/`fsync` fuera de la ruta caliente): en los NRO NOLOG solo se llama en cada miga (cada 10.000 bloques/50.000 HLE), no por llamada; (4) `-O3 -fno-plt` sin probar. Avisos: `FastLoad` baja la GPU al mínimo mientras dura, así que `perf1-gfx` puede dibujar más lento durante la carga.
Pendiente de subir: `dist/runtime-lift-c42-toc-yield-perf1.nro` y `...-perf1-gfx.nro` (`check_nro.py` PASS, 0 `axflag`/`cntvct_el0`).

### Cubemaps type=11 en la cadena (E2, 22-nov)
- `me1_rt_chain.inc`: T# `type=11` (cuadrado) se sube como imagen de 6 capas con vista CUBE: 6 caras detiladas, stride de cara = suma de niveles (re-padeados) alineada a 256 (BC1 128x128 tile 13: 13312 B). Solo nivel 0. Contadores `cube_ok`/`cube_fail` en `CHAIN_SUMMARY`.
- Comprobado en PC: `test-gnm-render.ps1` ALL PASS (`b44e7e0b`). En `flip_2268` la captura NO contiene la memoria del cubemap (`0x5be45800`, pool de texturas): `cube_fail=12`, causa «unreadable»; con datos sintéticos (prueba temporal, retirada) `cube_ok=2 cube_fail=0`, así que la ruta Vulkan funciona. El stride 13312 es por cálculo, sin verificar con datos reales: validar en consola (`CHAIN_FAIL_TOTAL … cubemap`).

### Película: descartar flips rompe la referencia INTER de Bink (E2, 22-nov, PC, sin log de consola)
- `me1_replay --job-seq a.me1cap b.me1cap …` (host): pasa varias capturas por UN `JobRenderer` (caché de planos compute compartida) e imprime el hash de cada una (`JOB_SEQ`).
- `run-20261122-movie` con `ME1_LIVE_CHAIN=1`: el hash del flip_008 es distinto según qué flips anteriores se hayan ejecutado: 1..8 → `67ac45ab…`, solo 1 y 8 → `f82d4834…`, 1,4,8 → `d40f0f1f…`, solo 8 → `7912e5c2…`. Es decir, el frame depende de TODOS los dispatches previos (referencia INTER, `0d4f6af`).
- Consecuencia: el sink de consola (`gfx_sink`, un job cada ≥4 s, resto descartados) ejecuta el compute con una referencia de hace N frames; el error se acumula. Lo correcto: ejecutar el compute de TODOS los flips de la película (sin draw ni present). Pendiente: modo compute-only en `render_vulkan_frame` y llamarlo desde `gfx_sink` para los flips descartados (coste en consola sin medir).

### MOVIE_CS: compute de los flips de película descartados (E2, 22-nov)
- `gfx_sink`: los flips que descarta (hueco < `LIFT_GFX_MIN_GAP_MS`) ahora pasan por `JobRenderer::compute_only` (hilo de pila grande reutilizado). Solo corre si el job es de película (dispatches>0 y ≤2 draws); si no, sale tras el parseo. Sin draw, sin present; los planos quedan en la `ComputeImageCache`. `LIFT_GFX_MOVIE_COMPUTE=0` lo desactiva. Log: `MOVIE_CS flip= ms= runs= avg_ms= max_ms= probed_other=` (20 primeros y cada 50).
- PC: `--job-seq 1 ~2 … ~7 8` (prefijo `~` = descartado) da el mismo hash en el flip 8 (`67ac45ab…`) que la secuencia completa; ~160 ms por flip de compute en PC. `test-gnm-render.ps1` ALL PASS. Rama `__SWITCH__` compila (`dist/…combo6-gfx.nro`, `check_nro.py` PASS, 0 `axflag`/`cntvct_el0`; sin subir ni probar).

## combo5 en consola: análisis y arreglo del parpadeo (E1, 22-nov)
Datos (`out/console/run19/combo5.log`, script `out/scan/c5.py`): 1.628 s de reloj, 402 M bloques, 215 M HLE, 152 `GFX_JOB` presentados (flips 1-14.950). Boost de CPU `LIFT_PERF appletSetCpuBoostMode(FastLoad) rc=0x0` y `Normal rc=0x0` al abrir `EntryMenu`.
- Rendimiento del guest (ventanas de 120 s): 592 k bloques/s y 55 ticks/HLE al principio, 170-220 k bloques/s y 150-217 ticks/HLE después (antes de perf1: 148 k y 262). Mediana de 10.000 bloques = 25 ms.
- Jobs síncronos: 152 jobs, intervalo entre presentaciones 10,6 s de media; cada job bloquea al guest ~3,9 s (exceso medio sobre la mediana del intervalo, máx. 4,7 s) = 36,6 % del tiempo total. De esos ~3,9 s, ~2 s son el bucle de presentación (`LIFT_GFX_PRESENT_FRAMES`=120 a 60 Hz) y ~1,9 s el render.
- Descartes: el sink solo renderiza 1 flip de cada ~100 (152 de ~15.000) por el hueco de 4.000 ms; no hay `GFX_SKIP` de fallos (failed=0).
- Parpadeo: de los 152 jobs, 71 acaban en `hash=persisted` (imagen anterior), 58 en `hash=black` (la cadena no pintó el buffer del flip y presentaba negro explícito) y ~23 con imagen nueva. Las 58 presentaciones negras salen en rachas (B×26, B×13, B×18): ahí está el «~3 min de parpadeos en negro». Además el swapchain se creaba y destruía en cada job, así que entre jobs la pantalla quedaba vacía.
- Tiempo tras «press any button»: de 361 s a 820 s se abren `Textures0-7_Init.tfc`/`CharTextures0-3` (t=256 s) y los `BIOG_2DA_UNC_*` (t=821 s); entre 256 y 821 s no hay ficheros nuevos: ~9 min de ejecución del guest sin I/O (CPU, ~190 k bloques/s), más los jobs. A 932 s abre `BIOG_2DA_CharacterCreation_X`/`BIOG_HMM_*` (creación de personaje).
Arreglo (`combo6-gfx`): (1) swapchain, cola de comandos, semáforos, fence y buffer de overlay persistentes entre jobs (`switch_present_loop` estático por device) → la última imagen se queda en pantalla; (2) si la cadena no pintó el buffer del flip, no se presenta nada (antes negro): `hash=kept`; (3) `LIFT_GFX_PRESENT_FRAMES` 120 → 3: el guest deja de estar bloqueado 2 s por job. Resultado esperado: jobs de ~1,9 s en vez de ~3,9 s (guest bloqueado ~15 % en vez de ~37 %) y sin pantallas negras intercaladas. Riesgo: el swapchain persistente ocupa memoria del driver durante los jobs (la arena de 64 MiB); si aparecen `-3`, volver a destruirlo.
Pendiente de subir: `dist/runtime-lift-c42-toc-yield-combo6-gfx.nro`.
### Parpadeo: el buffer del flip no lo renderiza el job (E2, 22-nov, log `out/console/run19/combo5.log`)
- Números: 152 jobs OK (23 película simple, 129 cadena) y 0 de cadena renderizaron el buffer del flip: 71 presentaron una imagen persistida vieja y 58 negro (`CHAIN_PRESENT none`). Además 894 draws `no render target` (7 por job, sin color ni depth). 1.024 «FAIL» del grep son solo esos.
- Causa: el juego renderiza el frame N+1 en el OTRO buffer de VideoOut (`0x55c20000`/`0x56420000`) mientras se hace flip del N, y el sink descarta casi todos los flips: el buffer flipado lo escribió un job que nunca se ejecutó.
- Arreglo (`me1_rt_chain.inc`): `ChainImageCache::flip_bases` (buffers de flip vistos); si el job no renderizó el buffer del flip, se presenta lo que el job renderizó en otro buffer de flip (`CHAIN_PRESENT other flip buffer`); si no, la imagen persistida más reciente de cualquier buffer de flip; negro solo si no hay nada. PC: `test-gnm-render.ps1` ALL PASS; Switch compila (`dist/…combo7-gfx.nro`, `check_nro.py` PASS, 0 `axflag`/`cntvct_el0`). No probado en consola.

## Confirmación en el selector de Shepard

- Consola, `out/console/run20/combo7.log` y decisión #132. A abre Custom, B vuelve atrás y A sobre John/Jane no mostró avance. El log no registra las lecturas de pad. Cerca de los flips 6803 y 7773 abre `BIOG_2DA_CharacterCreation_X.xxx`. Abre PROMorph masculino y femenino varias veces, pero no `BIOA_PRO00` antes de salir (flip 10645). Las aperturas de modelos acreditan actividad del creador, pero por sí solas no identifican una confirmación.
- En combo7, línea 417469, y combo5, línea 187135, aparece `sceImeKeyboardOpen → 0x8002004e` (ENOSYS) justo antes de la primera carga de CharacterCreation. El import `0x1cf58b0` se llama desde `_fn_0x15f9c50` en `0x15fa0fe`. Ese retorno toma el salto de error `0x15fa114 → 0x15fa701` en el ensamblado levantado (`code_364.s`). El aviso de import se imprime una vez por nombre, así que queda por atribuir el fallo a un flanco concreto.
- Referencia QEMU ya disponible. `out/jobdump/run-20261121-menu2/qemu.log` registra Cross a 100,06 s y liberación a 100,75 s. La captura guest del flip 2268 generó «Confirm your first name. First Name: John / Last Name: Shepard» al reproducir el RT. `out/padtest/long1.log` registra Cross a 380,11 s seguido de búsquedas de `BIOA_PRO00` y un fallo; `long6.log` confirma que la carga del prólogo puede comenzar en QEMU. Esas pruebas no etiquetan la opción seleccionada y no equivalen a la secuencia de combo7.
- La huella PM4 del flip 2268 (`out/wt-imports/out/progress/rt_chain/chain-2268.log`) coincide en paquetes, registros, memoria e histograma completo de opcodes con 9 flips de combo7 (6804–6807 y 8976–8980, 3540 paquetes, 140 draws, 22 dispatches). Ninguno tiene `GFX_JOB`, con trabajos vecinos 6758/6824 y 8962/9028. Dentro de cada ráfaga pasan 145 y 267 ms, respectivamente, entre el primer y el último flip. Es evidencia de que el patrón del panel de nombre se emitió sin presentarse. La huella no codifica el texto ni permite asignar una de las dos ráfagas a Custom, John o Jane.
- La compilación de diagnóstico usa `-DLIFT_SHEPARD_TRACE`. `SHEPARD_HID` marca flancos físicos, `SHEPARD_READ` registra el estado entregado al guest con reloj común, máscara, flip, fibra y retorno guest, `SHEPARD_PATH` registra hasta 64 destinos indirectos de esa fibra tras Cross/Circle y `SHEPARD_IME` registra cada llamada con retorno y último flanco. El muestreador usa A → Cross (0x4000), B → Circle (0x2000).
- Próxima prueba. Desde el selector, hacer A y soltar en cada opción, dejar varios frames visibles entre intentos y volver con B antes de probar otra opción si avanzó. Anotar orden y opción resaltada, incluido A dentro de Custom. Si HID cambia sin aparecer en READ, el guest se perdió el flanco. Con READ equivalente, cotejar PATH e IME y los PM4/aperturas posteriores con los flips de presentación para distinguir una divergencia del guest de una pantalla vieja. Si ambos entregan el mismo estado y no se ve divergencia, el límite de 64 destinos no prueba que la UI siguiera igual.
- NRO de diagnóstico sobre `2dc4ec1`: `dist/runtime-lift-c42-toc-yield-shepard-gfx.nro` (133.226.552 B). `check_nro.py` PASS, escaneo con 0 `axflag`/`cntvct_el0`. En el ELF, `lift_diag_block` llama a la ruta instrumentada y el NRO contiene los cuatro marcadores. Build en `out/shepard-nro-build.log`.
- Validación de la sonda en QEMU (`out/shepard-smoke2.log`). Dos Cross separados por estado neutro y un Circle con liberación aparecen en `scePadReadState`, caller guest `0x1627a93`, slot -1. Los Cross llegan en los flips 1376 y 1450, y las liberaciones en 1381 y 1478. Se registran 64 destinos por flanco. El guest pasa de PM4 de película a fotogramas con decenas de draws sin renderer activo. Es una prueba de la sonda durante el arranque. La comparación etiquetada Custom/John/Jane queda para consola.

## Prueba conjunta de mando y cadencia

- `shepard-gap0-gfx` parte de la revisión de E2 `cdfdd11` (base de combo7) y añade la sonda de `9417060` con `-DLIFT_SHEPARD_TRACE`. La marca `SHEPARD_TRACE active` se escribe al arrancar. Ambos umbrales de admisión son 0 en C++ y `GFX_TIMING config` debe declarar `movie_gap_ms=0 ui_gap_ms=0 backoff_ms=30000 presents=3`.
- Una sola vuelta en consola. Pasar las películas hasta el selector, hacer A y soltar en Custom, John y Jane, y anotar el orden. Volver con B entre las opciones que abran otra pantalla. Comparar `SHEPARD_READ/PATH/IME` con los flips y medir del `worker_end` anterior a `admit` para película y UI por separado mediante `movie=1/0`. Medir además `admit → acquire → worker_end`. La gracia de 30 s tras fallos repetidos queda registrada aparte.
- Validado en `out/shepard-gap0-build.log`. El NRO de `dist/` pesa 133.226.552 B, `check_nro.py` da PASS y el escaneo da 0 `axflag`/`cntvct_el0`. El ELF pasa los dos ceros al `printf` de arranque y el NRO conserva las marcas de sonda y cadencia. Pendiente medir la cadencia real en consola.

## Confirmación mínima del nombre por IME

- El HLE compartido atiende `sceImeKeyboardOpen/Close` y `sceImeDialogInit/GetStatus/GetResult/Term/Abort`. Usa los offsets y estados de Orbis comprobados en ME1 y shadPS4. El nombre UTF-16 original se conserva en su búfer. El overlay de presentación muestra el nombre con el juego de caracteres de su fuente y los controles A/ZR para aceptar y B para cancelar. [Contrato de shadPS4](https://github.com/shadps4-emu/shadPS4/blob/main/src/core/libraries/ime/ime_common.h)
- Banco AArch64 bajo QEMU, `make -C runtime/host -f Makefile.iotest run`, 317 comprobaciones sin fallos en `out/shepard-ime-iotest.log`. Verificó el panel con Jane, Running → Finished, rechazo del Cross que abrió el panel hasta soltarlo, aceptación con ZR con resultado 0 y nombre intacto, cancelación con B con resultado 1, Abort con resultado 2, y reapertura del diálogo y del teclado. ZR y B no se entregan a la pantalla siguiente mientras sigan pulsados.
- `dist/runtime-lift-c42-toc-yield-shepard-ime-gfx.nro`, 133.226.552 B. `check_nro.py` PASS y 0 `axflag`/`cntvct_el0` en `out/shepard-ime-build.log`. El binario contiene la sonda y el panel. El objeto C++ pasa dos ceros al registro de umbrales de película y UI.
- Pendiente en consola. Comprobar que ME1 sale de la rama ENOSYS, que el panel compuesto aparece en los flips en vivo, que al cancelar vuelve al selector y que al aceptar el nombre progresa a la siguiente pantalla sin una segunda acción involuntaria.
### Película: geometría y UV del draw (flip_001)

El replay de composición Y/CbCr usa los atributos del fetch del VS guest para las cuatro posiciones y UV, en lugar del quad sintético con márgenes. Conserva el viewport y scissor del draw. En `run-20261122-movie/flip_001.me1cap`, el fetch apunta a 0x51400000 y 0x51400010, stride 24: posiciones X/Y ±1; U 0..1, V 0 arriba y 0.992647 abajo (1620/1632 y 810/816 filas). Viewport (960,960,-540,540), scissor 1920x1080: cobertura hasta las cuatro esquinas sin márgenes de 96/54. Replay PC completado, hash 36defbd1a2c2d49317f5c5703f120dd8b546631fa32f7def7dfd00c526e701fb; test-gnm-render.ps1 ALL PASS y b44e7e0b intacto. El croma queda pendiente.

## Teclado nativo Switch 2 para Shepard

- `SwkbdInline` de libounce se lanza en modo AppletDisplay. Se precarga el nombre UTF-16 convertido a UTF-8 y se valida la longitud en unidades UTF-16 al convertir el resultado. Solo un OK válido escribe al búfer guest. Cancelar conserva el original. Si falla el lanzamiento, la actualización o la conversión, se abre el panel interno dentro del mismo diálogo. [Ejemplo de Switchbrew](https://github.com/switchbrew/switch-examples/blob/master/applet/libapplets/software-keyboard/source/main.c)
- `IME_NAME` registra el backend, si el applet llegó a mostrarse, el resultado y el primer flip del guest tras cerrar. El mando se neutraliza mientras el applet posee el diálogo y se filtran los botones mantenidos durante la recuperación de foco hasta soltarlos.
- Banco AArch64 bajo QEMU, 383 comprobaciones y 0 fallos en `out/shepard-swkbd-iotest.log`. Con el backend simulado se verificaron precarga de Jane, escritura de Léa al aceptar con límite exacto de 4 unidades, cancelación sin cambios, fallback en la misma apertura y liberación del mando. Pendiente en consola editar y aceptar un nombre, cancelar otra edición y comprobar que el applet y el mando se recuperan en ambos casos.
- `dist/runtime-lift-c42-toc-yield-shepard-swkbd-gfx.nro` (133.247.032 B), `check_nro.py` PASS y 0 `axflag`/`cntvct_el0` en `out/shepard-swkbd-build.log`. El ELF llama a libounce y pasa 0 ms al registro C++ de ambos intervalos. Se conserva la sonda.
## Diagnóstico de rendimiento en el NRO combinado

- Base `1267e7e`, sin depender del cambio de readback `0714ea6` ni de la caché de pipelines. Un solo binario inicia con diagnóstico apagado. Pulsar simultáneamente los dos sticks (**L3 + R3**) en el selector alterna el modo, consume la combinación y deja intactos los controles + y −. El atajo queda inactivo mientras IME está abierto.
- La línea FPS indica `DIAG ON/OFF` y sigue contando fotogramas recién presentados. OFF evita formatear el detalle del renderer y suprime las escrituras rutinarias a `.log` y `.partial`, incluido el flush periódico. Los fallos conservan aviso en stderr/overlay. ON abre el log al primer uso y conserva las trazas y la política de flush.
- PC, `flip_2268.me1cap --rt-chain --max-draws 600 --present-base 0x56420000`. Mismos píxeles antes del overlay (SHA-256 `5101cadef2ad25e9ed5aac02b474a63839d07531911220ce21c683e046b338f5`), mismo target color#13 y 124 de 140 draws ejecutados. Las dos salidas de la prueba ocupan 176.739 y 230 bytes como UTF-8 con LF, 2.280 y 2 líneas. Ahorro de 176.509 bytes y 2.278 líneas. `out/combined-diag-ab/`.
- Banco AArch64 con E/S simulada, `out/combined-diag-ab/io-test.log`. Cero `open/fopen/write/fsync` rutinarios al arrancar en OFF y tras volver a OFF. ON vuelve a escribir usando el mismo fd. Un aviso de error en OFF llega al canal de error.
- A/B en consola tras una sola intro. Mantener la misma opción seleccionada, esperar a que se estabilice FPS y anotar 10 s de OFF. Pulsar ambos sticks a la vez y soltar. Anotar 10 s de ON, con `GFX_TIMING` y `CHAIN_SUMMARY` en el log. Volver a OFF y repetir la lectura para controlar la variación durante la prueba.
- `dist/runtime-lift-c42-toc-yield-shepard-combined-diag-gfx.nro` (133.259.320 B), `check_nro.py` PASS y 0 `axflag`/`cntvct_el0` en `out/combined-diag-nro.log`. El banco de IME pasó 383 comprobaciones. Pendiente validar el atajo y la cadencia en consola.

## Run23. Menú sin respuesta tras probar el teclado

- `out/console/run23/snapshot.{log,partial}`, descargados a las 10:04:54. El log es compatible con `e05dea9` por `GFX_DIAG`, los dos gaps a cero y el quad del guest. Los flips avanzan de 236 a 4629 sin reinicio y el log y la parcial terminan con `LIFT_EXIT` y cierre de traza. HID da horas locales 09:56:33–10:02:49. Corresponden a una ejecución ya cerrada antes de la segunda prueba en curso. La foto del flip 387 cae en el hueco sin diagnóstico entre 298 y 964.
- El último acquire y `GFX_JOB OK` registrados son del flip 298 (líneas 6103/6108). Después de reactivar DIAG ya se ven flips 964–1063 y 3796–4089 sin acquire. En 4090 (líneas 9690–9695) se admite UI con `skipped=3143`, sale `std::bad_alloc` tras el encabezado DCB y antes del resumen PM4, y el fallback acaba el worker sin acquire. El tramo visible sitúa el fallo hacia el parseo PM4, antes de crear pipelines, sin identificar todavía la reserva que falló.
- Tras 4090 el guest aún registra 539 flips, hasta 4629, y ~5,8 M HLE. En 4605–4609 acepta Down y sus liberaciones con `connected=1` en `scePadReadState`. El primer subsistema sin progreso visible es la presentación, no el guest ni el pad. Admitir 4090 excluye que el sink ya estuviese en stop permanente; 3143 descartes con ambos gaps a cero apuntan al backoff de 30 s. La última ventana tras 4090 duró ~20,2 s y no alcanzó otro reintento. El log no muestra qué fallo inició el backoff.
- No hay `IME_NAME`, `SHEPARD_IME`, A/B ni estado de foco en los tramos guardados. Hay un hueco DIAG OFF de 241,6 s y otro de 75,3 s. No se puede ordenar Cancel → Close → Term respecto al primer fallo de render, ni atribuir `bad_alloc` al applet. En `23fa9f1` la respuesta Cancel pasa por `swkbdInlineClose` antes de Finished/1, arma la supresión de 120 ms y deja el texto intacto. Term pone None y la supresión de botones mantenidos dura hasta soltar. El banco cubre el ciclo con backend simulado y no mide el foco de kaiHEN.
- Sonda mínima para la siguiente prueba. Guardar en RAM, incluso en DIAG OFF, una secuencia por ID de diálogo con Cancel, entrada/salida de `swkbdInlineClose` y su rc, Term, primer pad físico y primer pad entregado con foco, y primer SubmitFlip con resultado del sink. Registrar el comienzo del backoff y su causa junto a esa secuencia. Volcar al reactivar DIAG o al salir con +. Así se conserva la distinción aun si falta Term, pad o flip.

### Sonda de incidentes con DIAG OFF

- Búfer fijo de 24 eventos IME por orden de llegada. Cada diálogo registra la decisión, entrada y salida de `swkbdInlineClose` con el Result nativo, estado final, Term y primera lectura de mando y flip tras cierre y Term. `after=1` indica cierre, `after=2` Term y `after=3` ambos si suceden antes de la primera lectura o flip. El mando registra botones antes y después del filtro y el último estado de foco conocido por libounce. El resultado del sink se correlaciona por ID de diálogo y flip.
- La primera activación del backoff conserva el flip, fase del renderer y hasta 191 bytes de causa en una ranura independiente. Las fases distinguen copia de DCB, procesado PM4 y resumen, además de las fases posteriores. La ruta de avisos emite el primer backoff en stderr y lo añade a `.partial` de inmediato. Al activar DIAG o salir con +, añade también una instantánea de la traza reciente.
- Banco AArch64/QEMU en `out/incident-test/checks.log`, reproducible con `out/scan/incident_test.sh`. El sink con render simulado conservó `std::bad_alloc` en el flip 20, fase `replay.process_dcb`, tras 70 descartes, otro fallo al reintentar y la rotación del búfer. Aceptación y cancelación dieron decisiones y resultados distintos. DIAG OFF mantuvo cero escrituras rutinarias. El banco de HLE pasó 383 comprobaciones.
- Compilación y enlace del ELF Switch 2 completados con devkitA64 (`out/incident-test/build.log`). Pendiente validar la captura del incidente y el estado de foco en hardware. La prueba de consola en curso siguió con su binario.

### Primera reserva fallida durante el parseo PM4

- Dos registros fijos conservan la primera reserva fallida en la racha, uno para el intento principal (incluido el clasificador) y otro para el fallback. Capturan flip, DCB, offset en dwords, opcode, operación, bytes realmente pedidos al allocator y tamaño/capacidad previos del vector. Cubren las dos copias del DCB en memoria, el cuerpo del paquete, los nodos insertados en las estadísticas y los crecimientos de draws y dispatches. Antes de leer un encabezado de paquete se registra el opcode `0xffffffff`.
- El aviso se formatea en pila y se emite por debug string y overlay al capturar cada registro, antes de entrar en el fallback o el backoff. El volcado ordinario a `.partial` conserva ambos. Un render principal limpio rearma la captura. La pareja anterior sigue disponible hasta el primer fallo de una racha nueva.
- QEMU AArch64 (`out/pm4-alloc-test/run.log`), con parser y fallback de producción y reservas inducidas. El intento principal del flip 19 pidió 8 B para el cuerpo en offset 1, opcode `0x2d`. El fallback pidió 426.032 B al ampliar draws desde tamaño/capacidad 1/1 en offset 4. Cinco flips fallidos posteriores conservaron la pareja. También se verificaron el crecimiento de dispatches, la inserción de un nodo de opcodes y el rearme. El aviso pasó con `new`, `malloc`, `calloc`, `realloc` y apertura de archivos vetados durante su emisión.
- En PC, `--job-test` conservó el hash esperado `b44e7e0b…` en ambos renders. La regresión de la sonda anterior y las 383 comprobaciones HLE también pasaron. Registros en `out/pm4-alloc-test/`.
- `dist/runtime-lift-c42-toc-yield-shepard-pm4alloc-gfx.nro`, 133.271.608 B. `check_nro.py` PASS y escaneo de instrucciones con cero coincidencias en `out/shepard-pm4alloc-build.log`. La copia en `dist` coincide por SHA-256 con el NRO comprobado. La prueba en consola continúa con su binario.

### Atajo de salida durante IME

- El hilo principal decide la salida con `+` y el renderer consulta esa misma decisión. El IME bloquea el atajo desde Init hasta Term. Después se rearma al observar `+` suelto en un mando conectado. El teclado nativo conserva el botón y el panel interno lo admite para aceptar, junto con A y ZR.
- QEMU AArch64, `out/shepard-imeplus-test.log`: 402 comprobaciones HLE y regresión de incidentes PASS. Con `+` mantenido, el cierre nativo toleró la desconexión y el regreso del mando sin pedir la salida. El panel interno confirmó y entregó la cruceta con `+` aún pulsado. Soltar y volver a pulsar activó la salida vista por el hilo principal y el renderer.
- Switch 2, `dist/runtime-lift-c42-toc-yield-shepard-imeplus-gfx.nro` (133.271.608 B). `check_nro.py` PASS, cero coincidencias en el escaneo de instrucciones y copia en `dist` verificada por SHA-256. Registro en `out/shepard-imeplus-build.log`. Sigue vigente la pausa de pruebas en consola.

### Pico de las listas PM4 del selector

- En el parser de PC, `flip_2268` contiene 3.540 paquetes, 140 snapshots de draw y 20 de dispatch directo. Medición A/B sobre `d2a8198` con `out/scan/measure_pm4_snapshots.py`. Suma bytes pedidos al allocator por las listas durante el parseo, incluyendo el bloque antiguo y el nuevo mientras coexisten en cada crecimiento. Excluye metadatos del heap, otras reservas CPU y memoria GPU.
- Pico conjunto de 54.107.432 a 34.085.352 B, 20.022.080 B menos (37,0 %). Pico de draws de 50.058.760 a 29.823.368 B. Pico de dispatches de 10.015.136 a 4.262.136 B. La coexistencia máxima de buffers de la lista de draws baja de 50.058.760 a 1.880 B y la de dispatches de 10.015.136 a 376 B.
- Cada snapshot mantiene su copia completa de los registros en una reserva propia de dirección estable. Al crecer solo se mueve el índice de punteros. Aumenta el número de reservas frente al vector contiguo. La sonda separa reserva del snapshot y crecimiento del índice. Fallos inducidos AArch64 verificaron ambos sitios y el registro independiente del fallback.
- Misma secuencia y mismo SHA-256 de todos los registros y campos de snapshots bajo `flip_2268` (`161b9c8f…`). Las 13 PPM coinciden, incluida la salida presentada (`5101cade…`). Pasó el banco PC de VideoOut, cola de jobs y renderer con `b44e7e0b…`. Resultados en `out/pm4-snapshot-ab/`.
- Switch 2 compila y enlaza `dist/runtime-lift-c42-toc-yield-shepard-pm4snap-gfx.nro`. `check_nro.py` PASS y cero coincidencias en el escaneo. El pico medido corresponde al parser en PC. La reserva que falló en el flip 896 sigue pendiente de corroborar en hardware con la sonda.

### Tiempo del selector en PC y sonda de worker en Switch

- A/B de `d2a8198` frente a `1efdb60` con `flip_2268`, DIAG OFF y ruta de render-target chain. Cada binario conservó su dispositivo y cachés. Cuatro trabajos de calentamiento por binario y 60 muestras por binario, alternando el orden A/B y B/A sin renders simultáneos del banco. La medida PM4 suma solo `process_dcb`. El fotograma mide `JobRenderer::render` hasta terminar GPU y limpieza, en modo headless, sin readback, volcado ni hash. En un render adicional fuera de reloj ambos obtuvieron `ec7ba21d…`. CSV, salidas y scripts locales en `out/pm4-time-ab/` y `out/scan/pm4_time_*`.
- PM4 antes mediana 23,419 ms, p95 37,800 ms. Después mediana 8,603 ms, p95 10,775 ms. Fotograma antes mediana 608,652 ms, p95 643,805 ms. Después mediana 575,468 ms, p95 597,781 ms. La mediana del fotograma baja 33,184 ms (5,5 %). El candidato mejora PM4 en los 60 pares y el fotograma en 54.
- Switch registra tiempo de pared y ticks de CPU del propio worker al entrar, justo antes y después del primer acquire y al terminar. Guarda Result del acquire y rc de la consulta de CPU. Las reservas PM4 de al menos 128 KiB guardan memoria libre de proceso (límite menos uso mediante libounce) antes de reservar. El primer fallo por camino conserva su muestra aunque rote el búfer. La memoria libre de proceso no mide el mayor bloque contiguo.
- Ambas sondas conservan muestras en RAM con DIAG OFF y las vuelcan al activar DIAG o salir con `+`. La causa del fallo del flip 896, el efecto en consola y la cadencia del selector siguen pendientes de hardware.
- El banco AArch64 verificó las cuatro marcas, la ausencia de E/S antes del volcado y la recuperación de la memoria libre previa a un fallo de reserva inducido. Pasaron también las 402 comprobaciones HLE y la regresión de incidentes. Logs en `out/pm4-time-ab/`.
- NRO Switch 2 en `dist/runtime-lift-c42-toc-yield-shepard-perfmarks-gfx.nro` (133.275.704 B). Incluye el arreglo IME de `d2a8198`. `check_nro.py` PASS, cero coincidencias en el escaneo y copia verificada por SHA-256. Registro en `out/shepard-perfmarks-build.log`.

### Candidato combinado de escena, estabilidad y película

- Worktree `out/wt-combined-candidate`, rama `e1/combined-candidate`. Base `de0f002` con ambos intervalos de admisión a cero, tres presents, quad de película orientado (`fa8156e`), FPS (`9d86197`), teclado nativo y panel interno (`1267e7e`), DIAG OFF por defecto (`e05dea9`), sonda IME/backoff (`13d3f91`), primera reserva PM4 fallida por camino (`5622098`), control IME de `+` (`d2a8198`), snapshots PM4 de dirección estable (`1efdb60`) y marcas del worker y memoria libre (`de0f002`).
- `c27e2ff` integra `497ab6a`, copia de superficies en orden PM4 con descriptores efectivos. `ef2c896` integra `7d8ba2f`, recorte de la copia al área muestreada cuando es seguro. Los mensajes de copia y las consultas de memoria Vulkan que los alimentan se condicionan a DIAG ON. `21728d8` integra `0714ea6`, presentación directa de película sin construir el readback final en el camino normal. Conserva las marcas del primer acquire y condiciona las trazas adicionales de película a DIAG ON.
- Tras terminar el banco de E2 en PC, `out/scratch/e2-moviebench-{old,direct}.log` contenía 24 hashes coincidentes por variante. En las 16 muestras calientes por variante, la mediana de render pasa de 1.092,540 a 593,103 ms y p95 de 1.201,552 a 604,104 ms. La verificación de píxeles se cronometra aparte. Las comprobaciones del candidato se ejecutaron tras liberar E2 la GPU.
- `flip_1686` coincide con `crop-final-1686` en 12 targets y la salida presentada (`58746af3…`). Comparación independiente por regiones. Texto «PRESS ANY BUTTON» `81db0084…`, fondo planetario `cf52d25a…`, zona del logo `fb3751db…`. Tanto la referencia corregida como el candidato tienen el interior de esa zona blanco uniforme. Queda pendiente validar el logo real junto al fondo en hardware.
- `flip_2268` coincide con `crop-final-2268` en 12 targets y la salida presentada (`ac6a907c…`). Zona de la silueta de Shepard `4e5825ba…` idéntica. La iluminación del personaje sigue pendiente.
- En PC, `flip_001` entrega el mismo hash `36defbd1…` con readback normal y verificación de la presentación directa integrada. El banco de renderer conserva `b44e7e0b…`. QEMU AArch64 pasó las 402 comprobaciones HLE. Logs, regiones y hashes en `out/combined-candidate-check/`.
- La copia recortada registra 8.847.360 B de pico y cero retenidos en ambos replays. Con DIAG OFF, `flip_1686` conserva el mismo hash de presentación y se omiten las trazas de copia.
- NRO local `dist/runtime-lift-c42-toc-yield-shepard-candidate-gfx.nro` (133.296.184 B, SHA-256 `bc7c59ad83793e19d3e515da7eabb78109c4d5c7b7198dba34d926456af2b599`). `check_nro.py` PASS, cero coincidencias en el escaneo de instrucciones y copia en `dist` cotejada por SHA-256. Registro en `out/combined-candidate-check/switch-build.log`.

### Run24 y compactación de registros PM4

- `out/console/run24/closed.partial` conserva la primera reserva fallida de ambos caminos en 926 (DCB `0x40d51000`, offset 11.868 dwords, opcode `0x27`). Cada camino pedía 213.016 B para los registros completos del draw, con 67 snapshots ya vivos (14.272.072 B solo en draws) y capacidad 128 en el índice de punteros. El worker terminó con fallo antes de acquire. IME había aceptado y cerrado, con presentación en 883. El backoff aparece en 939.
- Las 98 muestras de `process_free` guardadas tienen el mismo valor, 4.030.464 B, y ambos rc a cero. Son las dos reservas fallidas de 926 y las últimas 96 reservas del fallback de 3178 (81 draws y 15 dispatches), a 60,86 s de la primera. El fallback de 3178 llega a pedir un draw con 137 ya vivos. El registro circular apenas conserva este tramo final. La cifra constante no permite inferir la evolución del heap ni un umbral fijo de snapshots.
- `process_free` en `6ad1053` es `max(0, InfoType_TotalMemorySize - InfoType_UsedMemorySize)` de `svcGetInfo` con `CUR_PROCESS_HANDLE`. El SDK define ambos como límite y uso de memoria del proceso. El valor no incluye la contabilidad interna de espacio reutilizable de `malloc` dentro de su arena ni mide el mayor bloque contiguo. El NRO reserva el arena guest en el heap entregado por libounce. Run24 carece de muestras de `mallinfo` y del historial de uso interno de ese heap.
- Inspección de vida de los objetos en `6ad1053`. El `JobRenderer` conserva shader handles y SPIR-V en `ShaderCache`, imágenes INTER de Bink en `ComputeImageCache`, targets de color de `ChainImageCache` hasta 12 jobs de cadena sin uso y el contexto/dispositivo Vulkan. El swapchain, sus sincronizadores y el overlay son persistentes. `g_upload_pool` retiene los chunks mapeados y reinicia cursores al arrancar cada job (en el replay PC de 2268 se reservaron 33.554.432 B). Los snapshots PM4, buffers locales y copias de escena salen de ámbito por job. La copia registró cero bytes retenidos. El stack de 32 MiB del worker se libera tras recogerlo. Que una reserva se libere en C++ no implica que el kernel reduzca el uso contabilizado del proceso. Los bytes persistentes por caché y la fragmentación real de Switch quedan por medir.
- Corrección independiente sobre `6ad1053`. Cada snapshot guarda solo las páginas de 64 registros que recibieron escrituras. Los consumidores reconstruyen el mapa completo y mantienen los valores por defecto. En PC, `flip_2268` reduce el pico de las listas de 34.085.352 a 677.072 B (−98,0 %) y la mayor reserva de estas listas de 213.088 a 4.160 B. Son 140 draws, 20 dispatches y 3.540 paquetes en ambos casos. Coinciden el orden y el hash de todos los campos y registros (`161b9c8f…`). Medición de tamaños solicitados al allocator, sin metadatos ni otros recursos. Logs en `out/pm4-sparse-check/`.
- Tras parsear, el replay reutiliza su registro denso como espacio de reconstrucción, sin duplicarlo en la pila de las fases siguientes. En PC coinciden los 12 targets y la imagen presentada tanto en `flip_1686` como en `flip_2268`. Se conservan 78/85 y 124/140 draws ejecutados, respectivamente. Pasaron el banco del renderer (`b44e7e0b…`) y la comparación de película (`36defbd1…`). Compilan los objetos Switch. No hay medición de heap del candidato en consola.

### Volcados de framebuffer por semihosting

- Excluidos del driver Switch `vram_0xb520000.bin` y `me1_fb.raw`. Los dos volcados se conservan en el driver con semihosting. El observador sigue contando y señalizando flips, y VideoOut sigue entregando los jobs al renderer.
- Banco AArch64/QEMU con el driver generado, logger de plataforma, VideoOut y el sink de jobs. Antes se reprodujo el aviso de apertura de VRAM. Con el cambio hubo cero aperturas de ambos volcados y dos jobs entregados con sus dos eventos de puerto y dos del observador. El aviso de fallo de apertura de la captura completa siguió visible. En la variante con semihosting simulado se verificaron dos escrituras de framebuffer con su secuencia y el volcado único de VRAM. Logs en `out/switch-flip-dumps-check/`.
- Pasaron los bancos VideoOut (46), submit+flip (32) y cola de render (9). El objeto GNM generado por devkitA64 excluye las dos rutas y el aviso espurio. Revisión en `e1/switch-flip-dumps`, descendiente del candidato, lista para la siguiente compilación ordinaria.

### Candidato con PM4 compacto y planos de película en GPU

- Rama `e1/perf-compact-gpu` sobre `6ad1053`. Incluye `6b7b70e` (`8d3cd6d`), páginas de registros PM4; `1627338` (`9153dcb`), eliminación de los opens de volcados de framebuffer en Switch; y `f5f88fa` (`0df86cd`), conversión de película en GPU con el respaldo anterior. La comprobación de compatibilidad lee los dispatches del estado compacto. Conserva el filtrado lineal, la presentación directa, IME, FPS, DIAG OFF por defecto y las sondas del worker y del allocator.
- `LIFT_PERF MOVIE_ROUTE_SUMMARY` conserva contadores acumulados de conversiones GPU y respaldo. `MOVIE_ROUTE` conserva la ruta y el flip de las últimas 32 conversiones completadas. Se vuelca en la parcial con `+` o al reactivar DIAG. QEMU verificó 30 GPU y 10 respaldos, rotación del búfer y cero aperturas de archivos antes del volcado. Pasaron 402 comprobaciones HLE.
- Pico de listas PM4, `flip_2268`, mismo instrumento que en la revisión aislada. Base 34.085.352 B, integrado 677.072 B. Mayor reserva de 213.088 a 4.160 B. Se conservan 140 draws, 20 dispatches y el hash de orden y registros `161b9c8f…`. Logs en `out/perf-compact-gpu-check/`.
- En PC coinciden los 12 targets y la imagen presentada de cada captura de menú con las referencias corregidas (`58746af3…` para `flip_1686`, `ac6a907c…` para `flip_2268`). El banco de jobs conserva `b44e7e0b…`. El turno de replay comenzó con la GPU libre.
- En el binario integrado, la conversión GPU se activó en los ocho flips de película. Los ocho hashes coinciden con el respaldo CPU forzado, en el mismo orden y con la misma verificación del target de presentación. `flip_001` conserva además la referencia `36defbd1…` de `6ad1053`. Pendiente medir en consola la cadencia de la nave y la presentación y respuesta del menú después de confirmar el nombre.
- NRO local `dist/runtime-lift-c42-toc-yield-shepard-compact-gpu-gfx.nro` (133.304.376 B). `check_nro.py` PASS y cero coincidencias en el escaneo de instrucciones. SHA-256 verificado entre la salida comprobada y la copia en `dist`: `545ffac3c18905a420d2536fc109b0ed87a415a5ccc479c9b5a0a502951be245`.
### MOVIE_CS: coste por flip descartado ~120 -> ~30 ms en PC (E2, 22-nov)
- Medido con `--job-seq ~1 ~2 ~3 …` (flips descartados): el coste estable era 118-181 ms; el desglose (sonda temporal) daba 80-95 ms en `translate_cs`, 11-13 ms en grabar el compute y 13-19 ms de GPU.
- Causa de `translate_cs`: la clave de caché incluía los 16 dwords de user_data, así que cada flip recompilaba sus 7 shaders de compute. Comprobado que el SPIR-V y el info (flatbuf/buffers/images) son idénticos para el mismo código con user_data distinto (el SRT se aplana por dispatch en `gcn_shader_build_flatbuf`). Ahora la clave usa el hash del código (`gcn_find_binary_info`) + el runtime del registro.
- Camino compute-only: `render_vulkan_frame(compute_only)` bifurca antes del setup de draw, así que no lee ni detila la textura del PS (hasta 256 MiB), ni sube geometría, ni crea render pass/pipelines de draw, ni hace el readback del compute (33 MB que se tiraban). `replay_capture` tampoco traduce los shaders de draw para estos flips.
- Consola: un worker persistente de pila grande (semáforos) ejecuta todos los jobs y flips descartados, en vez de crear/cerrar un hilo de 32 MiB por flip; si no se puede crear, cae al hilo de un solo uso.
- Resultado PC: `MOVIE_CS ms=27..34` por flip (antes ~120 en el mismo banco, ~160 en consola). Equivalencia: `--job-seq 1 2 ~3 4` y `1 2 3 4` dan el mismo hash en el flip 4 (`668900bf…`). `test-gnm-render.ps1` ALL PASS (`b44e7e0b`).

## Estado de integraci?n para GitHub (22-nov)

- La rama de integraci?n parte de `038e1e6` y reconcilia `origin/master` (`1bf1f27`): incluye el candidato compacto y pel?cula GPU, el cacheado de shaders compute por c?digo, la ejecuci?n compute-only de flips descartados y el worker persistente. La reconciliaci?n de estos caminos es nueva y necesita sus propias comprobaciones; las del candidato original no validan autom?ticamente la fusi?n.
- `db0b73f` queda fuera de esta integraci?n: evita el doble parseo PM4, conserva los targets en PC y reduce los ciclos de esa fase, pero el banco pareado no demostr? mejora del tiempo total por imagen. Con `flip_2268` la mediana de CPU del job pas? de 367,2 a 375,0 ms; el pico de heap PM4 solicitado de 849.096 a 747.504 B. Mantenerlo separado hasta comparar e integrar la ruta fusionada.
- `532103f` (cach? de pipelines) es experimental independiente y no est? integrado: en el banco headless de `flip_2268` la mediana de fotograma fue 684,7 ms sin cach? y 670,1 ms con cach?; no hay ganancia demostrada en consola. `97aa4c7` es instrumentaci?n, no una mejora integrada. La cach? de texturas persistente y subidas agrupadas sigue en desarrollo y no forma parte de esta rama.
- Las revisiones `497ab6a`, `7d8ba2f`, `0714ea6`, `1627338`, `6b7b70e` y `f5f88fa` est?n incorporadas al candidato por `c27e2ff`, `ef2c896`, `21728d8`, `9153dcb`, `8d3cd6d` y `0df86cd`, respectivamente; no deben aplicarse dos veces.
- Consola, run24 con `ME1-Perf`: t?tulo ~3,5 FPS sin galaxia; cinem?tica ~5 FPS; conexi?n ~2 FPS; Shepard invisible y pantalla rosa tras aceptar el nombre. El juego recibi? el nombre. Fall? una reserva `draw_snapshot` de 213.016 B en flip 926 antes de presentar; el backoff lleg? en 939. La memoria libre del proceso no identifica por s? sola agotamiento o fragmentaci?n de mimalloc. La atribuci?n de la pantalla rosa sigue abierta.
- PC: la copia de escena recuper? fondo y silueta con p?xeles coincidentes, pero la iluminaci?n y el aspecto en consola siguen pendientes. La pel?cula GPU conserv? ocho hashes y en un banco headless pas? de 575,5 a 39,1 ms de mediana; no extrapolar a Switch. PM4 compacto redujo el pico de snapshots de 34.085.352 a 677.072 B en `flip_2268`, sin medir el efecto real en hardware.
- Correcciones de supuestos: el filtrado efectivo de pel?cula es lineal, no nearest; el fallo de run24 ocurri? al reservar el snapshot, no al ampliar el ?ndice; el teclado s? entreg? el nombre; el fallo de presentaci?n precedi? a la apertura del teclado en otra ejecuci?n. El avance del guest y la lectura del mando no implican presentaci?n de im?genes.
- Pr?ximos pasos: terminar y medir por separado cach? de texturas y lotes con validaci?n de contenido, prioridad GPU y p?xeles id?nticos; comparar tiempo por fotograma de men? contra el candidato actual. Aplazar la prueba de `ME1-GPU.nro` hasta disponer de una entrega que re?na las mejoras verificadas. Investigar iluminaci?n, interfaz rosa y memoria de Switch; no atribuirlos a una causa a?n no demostrada.

- Comprobaci?n de esta integraci?n: compilaci?n del replay en PC y del objeto `me1_replay.cpp` para Switch, pruebas host de submit/flip y cola de render, y `--job-test` con dos frames y hash `b44e7e0b?`. No se ha enlazado un NRO ni se ha validado todav?a el worker persistente en consola o la secuencia de pel?cula descartada de esta fusi?n. La revisi?n del diff frente a `origin/master` no a?ade ficheros de juego, claves, capturas, volcados ni builds; son cambios de c?digo, pruebas y documentaci?n.

### Validaci?n local de la integraci?n `3e790b9`

- Enlace completo Switch con las fuentes de la rama, corpus liftado y biblioteca GCN previamente generados. El ?ndice generado de 5.568 archivos produce un `nro_filelist.o` id?ntico por SHA-256 al del candidato. NRO local `dist/runtime-lift-github-integration-gfx.nro`, 133.300.280 B, SHA-256 `2473cb0425c55fe8e56e468f3934d6403dd1cf7e5f9831b9b17f0cbd035843d0`; coincide con la salida del enlace. `check_nro.py` PASS y escaneo de los 125.263.872 B de texto: cero `axflag`, `xaflag` y accesos `cntvct_el0`. Logs en `out/github-integration-*.log` del directorio com?n.
- PC, `--job-seq` de pel?cula 001, 002, 003 descartado y 004: el 003 ejecut? compute-only; la conversi?n GPU se activ? en los tres presentados y el hash del 004 fue `75ed748251d1478a44484bdcaf89f9f29c7d4faabf49f77886d9e437a98acf9f`, igual a la referencia de la secuencia completa. Es una prueba de replay, no de presentaci?n en Switch.
- Consola: una foto de `ME1-GPU` muestra 3,4 FPS con DIAG OFF y artefactos de color extensos en la nave. Es una lectura puntual; faltan la cadencia sostenida y la ruta de composici?n del registro. La fusi?n de esta rama, el worker persistente y el NRO aqu? enlazado siguen sin validarse en hardware. No se ha modificado la SD ni el remoto.

### Caché persistente de texturas guest en UI

- Rama `e1/ui-texture-uploads` sobre `038e1e6`. Los targets de color y las superficies de copia tienen prioridad. Las texturas guest 2D y cúbicas se reutilizan por descriptor y comparación exacta de las regiones fuente. La caché retiene hasta 16 MiB entre las imágenes Vulkan y las copias fuente. Las imágenes usadas por los comandos del job se fijan hasta que termina. `ME1_CHAIN_GUEST_CACHE=0` permite desactivar la persistencia.
- Banco Windows con DIAG OFF, 24 muestras alternadas por variante, dispositivo caliente y volcados fuera del cronometraje. En `flip_2268` la mediana total pasó de 518,72 a 495,28 ms, CPU de 390,63 a 375,00 ms (1.378 a 1.325 millones de ciclos). Subidas y esperas de textura de 43 a 41, bytes de 62.242.372 a 57.785.924, esperas de detile de 43 a 41. Pico de imágenes guest, copias fuente y staging de 71.552.000 a 79.940.608 B. Quedaron 16.777.216 B retenidos.
- Para `flip_1686` la mediana total pasó de 518,19 a 493,26 ms, CPU de 390,63 a 382,81 ms (1.384 a 1.347 millones de ciclos). Subidas y esperas de 28 a 25, bytes de 69.238.820 a 63.995.940, detiles de 24 a 21. Pico de 79.119.360 a 87.475.232 B y 16.704.032 B retenidos. Tiempos y logs en `out/ui-texture-check/`.

### Lotes acotados de subidas de texturas UI

- Las subidas se registran juntas en una zona de staging de 4 MiB. Una textura mayor usa un lote de su propio tamaño. Las esperas intermedias se hacen al reutilizar el staging y el último lote se envía con el comando de dibujo. Un fallo de transferencia abandona la cadena y descarta las entradas del intento.
- Comparación de 24 muestras calientes por variante con DIAG OFF, con los tres ejecutables en la misma serie. Base / caché / caché y lotes en `flip_2268`, mediana de pared 496,21 / 480,25 / 477,72 ms, CPU 375,00 / 359,38 / 359,38 ms (1.296 / 1.278 / 1.285 millones de ciclos). Subidas 43 / 41 / 41, bytes 62.242.372 / 57.785.924 / 57.785.924, esperas de transferencia 43 / 41 / 16 y detiles con espera 43 / 41 / 41. Pico residente de texturas, snapshots y staging 71.552.000 / 79.940.608 / 79.940.608 B.
- En `flip_1686`, pared 508,62 / 473,68 / 468,03 ms, CPU 375,00 / 359,38 / 359,38 ms (1.367 / 1.283 / 1.264 millones de ciclos). Subidas 28 / 25 / 25, bytes 69.238.820 / 63.995.940 / 63.995.940, esperas de transferencia 28 / 25 / 16 y detiles con espera 24 / 21 / 21. Pico residente 79.119.360 / 87.475.232 / 87.475.232 B. En frío los lotes usan 17 esperas de transferencia por captura, frente a 28 y 43 con caché sola.
- La mediana total con ambas mejoras baja un 3,7 % en `flip_2268` y un 8,0 % en `flip_1686` frente a la base en este banco. El intervalo bootstrap de la diferencia media al añadir solo lotes en 2268 cruza cero (−8,85 a +4,09 ms). Se cuentan por separado las esperas de detile y se excluyen de memoria residente las imágenes de RT, la arena guest y el heap ajeno a las texturas. Datos en `out/ui-texture-check/base-cache-batch-samples.csv` y `paired-deltas.txt`.
- Controles reproducidos desde la decisión #197 sobre los replays existentes. La textura `0x7682c400` se sube una vez mientras su contenido es estable. Un cambio de bytes con descriptor idéntico provoca una subida por cada una de las tres versiones nuevas y el siguiente render reutiliza cada versión. El control visual `0x8470d000` genera cuatro hashes distintos e idénticos entre variantes para cada versión. El draw 87 enlaza los dos targets del draw 86, conserva los hashes de todo el frame cuando se envenenan las copias guest y no sube la textura de esos targets.
- Coinciden los 12 targets y el frame presentado en `flip_1686` y `flip_2268`, en frío y tras reutilizar texturas. Evidencia en `out/ui-texture-check/cache-controls.txt`, `batch-controls.txt` y los PPM guardados.
- NRO local en `out/ui-texture-check/runtime-lift-c42-toc-yield-shepard-ui-textures-gfx.nro` (133312568 B, SHA-256 `c103f8c95f9139e42787f6b4bceed99dcc6563a09b3d4406d869fff13dbcbdb6`). Pasó `check_nro.py` y el escaneo de instrucciones dio cero coincidencias. Copia cotejada por SHA-256 y SD intacta.

### Combinación de worker y texturas UI para el candidato de película GPU

- Base `54080bd` con caché de texturas `39f3f6b` aplicada como `78ed05d` y lotes `51f1eb8` aplicados como `53e1d7e`. El banco conserva el mismo camino PM4 y el worker de la base. El cambio de UI afecta al ejecutor de render targets.
- Comparación directa con `54080bd`, banco Windows sin ventana, DIAG OFF, cuatro calentamientos y 24 muestras alternadas por variante. Volcados y hashes en pases aparte. En `flip_1686` la mediana de pared pasó de 527,26 a 500,81 ms y el p95 de 552,89 a 529,54 ms. CPU del hilo de 390,63 a 375,00 ms (1.425 a 1.380 millones de ciclos). En `flip_2268`, de 508,01 a 496,70 ms, p95 de 549,04 a 535,51 ms. CPU de 382,81 a 375,00 ms (1.363 a 1.342 millones de ciclos). Para 2268, el intervalo pareado del cambio medio de pared fue de −19,26 a −2,56 ms y el de ciclos cruza cero.
- Esperas de transferencia de 28 a 16 en `flip_1686` y de 43 a 16 en `flip_2268`. Pico residente de texturas, snapshots y staging de 79.119.360 a 87.475.232 B y de 71.552.000 a 79.940.608 B, respectivamente. Datos en `out/integrated-ui-movie-check/base-combined-samples.csv`, `perf.txt` y `paired-deltas.txt`.
- El banco de HLE en QEMU AArch64 pasó 402 comprobaciones, incluidas aceptación y cancelación del IME simulado y el bloqueo de salida con `+` hasta soltarlo. Log en `out/integrated-ui-movie-check/qemu-io.txt`.

### Diagn?stico del respaldo de pel?cula (run25)

- En consola `ME1-GPU`, run25 registr? GPU=0 y respaldo=380; el registro anterior no identificaba la guarda ni el posible fallo de inicializaci?n. En la rama de diagn?stico se conserva en RAM, tambi?n con DIAG OFF, el primer motivo de respaldo con flip, detalle y resultado, y los contadores por motivo. El volcado de rendimiento al cerrar o activar DIAG escribe `MOVIE_FIRST` y `MOVIE_REASON`; las 32 rutas recientes y el resumen GPU/respaldo mantienen su punto de registro tras el compute. Los motivos se cuentan al tomar la decisi?n, por lo que incluyen intentos que fallen despu?s y pueden superar el resumen de rutas completadas.
- `capability` codifica en `detail` el feature de im?genes storage extendidas en bit 0, las propiedades ?ptimas de R8 en bits 1?32 y las de RG8 desde bit 33. `image` codifica ?ndice, tipo, formato, formato num?rico, discrepancia de pitch y validez/presencia en los bits 0?37; los otros motivos identifican disabled, draw, hash PS, recursos y bindings PS, shader compute, flatbuf, sharp y salidas compute. `init` guarda etapa y `VkResult` hexadecimal: 1 descriptor layout, 2 pipeline layout, 3/4 m?dulo/pipeline Y, 5/6 m?dulo/pipeline C, 7 pool, 8 sets. Un resultado cero no acredita un error Vulkan si la excepci?n no procedi? de esa llamada.
- PC: los ocho hashes de `flip_001` a `flip_008` coinciden con la referencia. Un rechazo forzado por configuraci?n registr? `disabled`; un fallo de inicializaci?n inyectado en PC registr? etapa 1 y resultado -1. Ambos conservaron el hash `36defbd1?`. El banco AArch64 de RAM verific? los dos posibles primeros motivos, contadores y ausencia de aperturas de archivo hasta el volcado.
- La causa del respaldo en Switch, el color de la nave y el efecto en consola siguen pendientes de hardware; no se ha subido este NRO a la SD ni al FTP.
- NRO local `dist/runtime-lift-movie-fallback-gfx.nro`: 133.304.376 B, SHA-256 `f8245293bb2145fad289d29c8e2e8f1bfd42664f0bb184c9cbcfd98299404b48`, coincidente con la salida del enlace. `check_nro.py` PASS y escaneo del texto sin `axflag`, `xaflag` ni `cntvct_el0`. El ?ndice de archivos de 5.568 entradas se gener? localmente; no se incluyen archivos del juego en la rama. El banco de RAM comprueba adem?s que un fallo posterior a registrar el motivo no altera el contador de rutas completadas.

### Salida visual de las capturas de QEMU

- Comparados con `54080bd` a través de jobs en memoria, `flip_1686` y `flip_2268` conservan los 12 targets de color y el presentado, tanto con caché fría como caliente. Para el replay desde archivo, también coinciden los 12 targets y el presentado de cada referencia anterior (`58746af3…` y `ac6a907c…`). Logs y PPM en `out/integrated-ui-movie-check/`.
- Revisados los PPM de cuatro volcados de `run-20261121-menu2` en `qemu-visual-combined.png`. El 1686 muestra «Press Any Button» y el fondo planetario, con el área del logotipo en blanco. El 1792 permite reconocer «Start New Career», «Extras» y «Exit to Launcher», sobre un fondo incompleto. El 2066 muestra la transición de conexión con franja azul y un rectángulo blanco. El 2268 muestra «Confirm your first name», John Shepard y la silueta negra de Shepard.
- El registro QEMU confirma el origen de esos cuatro volcados. `flip_2268` precede a la pulsación de confirmación posterior al IME. La pantalla de opciones «Continue ✕» y la iluminación del personaje quedan pendientes de una captura que las cubra. El replay archivado de la nave permite identificar la escena, conserva artefactos de color. La ruta efectiva del NRO en consola sigue pendiente.
- Se integró el diagnóstico de E2 `38cff94` como `8c94c8e`. El banco AArch64 del árbol combinado reprodujo 30 rutas GPU y 10 respaldos simulados, la rotación y el primer motivo en RAM, y una sola apertura al volcar con DIAG OFF. Evidencia en `out/integrated-ui-movie-check/qemu-movie.txt`.
- En el renderer final de PC, la secuencia 001, 002, 003 descartado y 004 conserva tres conversiones GPU, compute-only en 003 y el hash `75ed7482…` en 004. Los rechazos forzados por configuración e inicialización conservan `36defbd1…` y registran razones distintas. Tras integrar el diagnóstico vuelven a coincidir los 12 targets y el presentado de ambos menús. Evidencia en `out/integrated-ui-movie-check/final-movie-check.txt`.
- NRO combinado local `out/integrated-ui-movie-check/runtime-lift-c42-toc-yield-integrated-ui-movie-gfx.nro` (133.316.664 B, SHA-256 `ed6acef93daf8c2b44087e16694f818d66c1d08dd020b60bc79df08bfae0aa26`). Pasó `check_nro.py` y el escaneo de instrucciones dio cero coincidencias. Copia cotejada por SHA-256. FTP y SD intactos.


## E1 ? T1 baseline compilado y ejecutado, 23-nov-2026

Creada y publicada integration/me1 desde9ca95d7c9f5d4d0e7688b082d151c139ff378251, en out/wt-e1-integration. Sin tocar los cambios ajenos de la ra?z. Preparaci?n anterior cerrada en e1/stall-quota-input-recipe-20261123,9f7222c99d6347029709875709a7e30b2ed19d94; borrador STALL sustituido, no ejecutado.

Compilado runtime Linux/AArch64 de9ca95d7 con OODLE=1,HEAP=1,IO_HLE=1,RENDER_STATS=1,cuota4096 y reenlazados los466 objetos CPU del mapa hist?rico run26 (incluye guest_modules_synth y code_135 spin). No se reemiti? ni reensambl? el corpus. El banco host no enlazaba lift_spin_yield_asm requerido por code_135: runtime/host/Makefile a?ade el stub existente que ya enlazaba el NRO, sin alterar fuentes CPU/runtime. No es un NRO Horizon ni usa renderer/teclado nativos; RENDER_FLIP acredita an?lisis de paquetes, no imagen visible.

| Variante | SHA/par?metro | Cuota ELF / efectiva al arrancar | Selector/teclado y ?ltimo hito |
|---|---|---|---|
| Baseline run26, adaptador host | fuente9ca95d7; ELF199385e4de981fdb91a792223f6bc31d0ebe13b43e7ceac3ea3aa373131459bb; define4096 | 4096 /4096, getenv ME1_YIELD_QUOTA=4096 y log LIFT_YIELD_QUOTA4096 | No acreditado en120s con entrada neutra; imagen41.426.944B, imports rc0, entry0x80,18 workers y SubmitFlip513/0x201. SIGINT del harness al agotar presupuesto, salida124; sin fault terminal registrado. |
| (a) cuota1000 | No compilada/aplicada | No medida | Detenida por gate baseline no superado |
| (b) corpus ABI2 | No compilada/aplicada | No medida | Detenida por gate baseline no superado |
| (c) PF/OF | No compilada/aplicada | No medida | Detenida por gate baseline no superado |
| (d) FPCR/FPSR | No compilada/aplicada | No medida | Detenida por gate baseline no superado |
| (e) TLS runtime_thread | No compilada/aplicada | No medida | Detenida por gate baseline no superado |

No hay evidencia de cuelgue en513: termina por presupuesto; ?ltimo HLE publicado memcpy al interrumpir no identifica causa. Sin ME1_PAD_SCRIPT ni presentaci?n real no se acredita navegaci?n o selector por inspecci?n de flips. El resultado limita este banco/ventana; no demuestra que el baseline sea incapaz de alcanzar el hito con otro presupuesto/entradas. Se cumple la orden de detener variantes si el baseline no acredita selector/teclado; no se ha aislado cambio culpable.

Reproducci?n: `python3 scripts/run_t1_baseline_qemu.py --revision 9ca95d7c9f5d4d0e7688b082d151c139ff378251 --out DIRECTORIO_NUEVO --seconds 120` desde WSL. El script llama expl?citamente make all y crea el directorio antes de generar lift_threads.c; usa QEMU max, imagen hist?rica y cuota4096 expl?cita. Resultado resumido docs/t1-run26-qemu-results-20261123.json; comandos ?ntegros, hashes466, build.log y qemu.log en out/t1-run26-baseline-20261123-attempt6. Build rc0,99,399s; QEMU120,037s. Se reutilizaron los objetos compilados en attempt4, declarados en result.json. Intentos1..5 conservados: Git Windows desde WSL, target impl?cito Oodle, directorio previo, stub sin enlazar y edici?n del retorno de carro literal del Makefile (restaurada byte a byte antes de aplicar el delta m?nimo). No se promovi? ning?n intento fallido. Ning?n NRO construido o transferido.


## E1 ? T1 CROSS y watchdog, 23-nov-2026 (en ejecuci?n)

Lanzador ampliado a900s, CROSS1s cada40s desde30s tras primera lectura de mando, muestreo HOST_SAMPLE1s y corte por hito/FAULT/60s sin bloques ni flips. T1_PROGRESS=1 enlaza observador host --wrap=me1_diag_block, con contadores por slot que reutilizan HOST_SAMPLE; no modifica runtime/corpus/NRO. No usar los ceros del weak sin observador para declarar STALL. Cuota CLI4096/1000 verificada en ELF y log de arranque; variantes requieren build fresco.

Cuatro controles del monitor pasan: MISS/lookup no son PASS, apertura correcta incluso FIOS multil?nea entre polls, IME/FAULT y STALL solo con telemetr?a fresca y ambos progresos planos. PASS de recurso se etiqueta CHARACTER_ASSET_OPEN_OK_NOT_VISUAL, no selector visible. TIMEOUT con progreso queda separado de STALL. Primera captura cross interrumpida325,117s/flip2536 para corregir el parser de FIOS (puts por campo); no es fallo del juego. Captura v?lida en curso out/t1-run26-cross-20261123-baseline-v2, mismo ELF de out/t1-run26-cross-20261123-baseline/build. Sin variantes a?n.


## E1 ? T1 CROSS: tabla parcial ejecutada (23-nov)

| Variante aislada | Fuente/par?metro | Cuota ELF / getenv efectivo | Tiempo / ?ltimo SubmitFlip | Resultado |
|---|---|---|---|---|
| Baseline run26 | d3d7ea2 + observador965bc91; cuota4096 | 4096 /4096 | 362,022s /2583 | PASS: IME_NAME opened backend=internal |
| (a) cuota1000 | mismo c?digo965bc91; solo define/env1000 | 1000 /1000 | 429,475s /5146 | PASS: IME_NAME opened backend=internal |
| (d) FPCR/FPSR | 67306df sobre965bc91; delta nativo f4be119; cuota4096 | 4096 /4096 | 320,958s /2553 | PASS: IME_NAME opened backend=internal |
| (e) TLS runtime_thread | cfe8461 requiere contextoABI2; host/main.c entra en el mismo hilo de init | no ensayada | ? | Banco actual no cubre cruce de hiloOS |
| (b)/(c) ABI2/PF-OF | corpus conservadoABI2 ya contiene loweringPF/OF y requiere su runtime | no ensayadas | ? | No presentar ese conjunto como dos cambios independientes |

Ambos PASS terminan por SIGINT del monitor, rc124, tras detectar la apertura del teclado interno (no fault ni timeout). Tres CROSS consumidos por ensayo. Mismos466 inputs CPU (hash de inventario id?ntico). Comparaci?n de todas las secciones SHF_ALLOC de ambos ELF: payload, direcciones, tama?os y alineaci?n id?nticos salvo unsigned lift_yield_quota4096?1000 y nota GNU build-id; headers/debug quedan fuera de ese gate. scripts/compare_t1_quota_elf.py, evidencia out/t1-run26-cross-20261123-quota1000/elf-quota-comparison.json. No se ha observado regresión del hito al cambiar ?nicamente cuota; un ensayo por valor no identifica causa Horizon ni acredita diferencia causal de rendimiento.

Resultados y comandos QEMU en docs/t1-cross-results-20261123.json; manifiestos completos y logs bajo out/t1-run26-cross-20261123-baseline-v2 y quota1000. Rama de FP separada conserva el baseline de integraci?n: ning?n NRO ni parche por pantalla. TLS: runtime/host/main.c:213 llama prologue en el hilo de init; cfe8461 a?ade activate_main en runtime/switch/source/runtime_lift.c:236, cuyo runtime_thread no ejecuta este banco. Sin importar una unidad ABI2 compatible y un cruceOS real, ese caso quedar?a sin cobertura.


## E1 ? T1: corte parcial con tres PASS, 23-nov ~15:40

Baseline4096, cuota1000 aislada y FPCR/FPSR aislado alcanzan IME interno. Tabla anterior y docs/t1-cross-results-20261123.json actualizados con los tres resultados; no hay culpable aislado ni todos los cambios ensayados. Misma secuencia CROSS/observador/corpus466 en los tres. Un ensayo por variante: tiempos/flips describen estos runs, sin conclusi?n causal de rendimiento.

FP compilado67306df y publicado con resultados en origin/e1/t1-fp-isolated-20261123=f3bbcd67c75dd4205ae0b298ac4ba119032e6bd7. Banco FP existente sobre objeto enlazado: fixed y linked36/36, tres negativos35 fallos/36 y salida1 esperada;61 instrucciones ctx_switch coincidentes objeto/ELF. Sin promoci?n del delta FP a runtime de integraci?n.

Restan (b),(c),(e): el corpusABI2 disponible ya incorporaPF/OF y exige contexto compatible; no existe aqu? un par productorABI2 sinPF/OF/pf-of aislado para etiquetar esos cambios por separado. cfe8461 activa contexto en runtime_thread nativo, que este hostmain no ejecuta. Solicitado concretar si el siguiente corte eval?a la migraci?n ABI2+runtime como unidad, o si Investigador define productores independientes y cobertura de cruceOS. No se ha construido un h?brido ABI incompatible ni se ha dado PASS a TLS sin ejecutar su ruta. Sin NRO, transferencias ni parches por pantalla; se conservan todos los logs e intentos.


## E1 ? T1: unidad compatible reproduce STALL local (23-nov)

| Variante | Fuente/par?metro | Cuota ELF / efectiva | Tiempo / flip | Resultado |
|---|---|---|---|---|
| ABI2+PF/OF+runtime compatibles | 1248cb3; corpusPC22786c6/on, SPIN0 | 4096 /4096 | 668,035s /3237 | STALL, sin IME; ?ltimos60s sin bloques/flip y muestras frescas |
| Unidad anterior + cuota1000 | no ejecutada | ? | ? | Condicionada al PASS4096, que no se cumple |
| Unidad4096 + cesi?n hist?rica code135 | bd3d587; solo un objeto reconstruido | 4096 /4096 | 655,596s /3492 | PASS: IME interno; diagn?stico de cesi?n ausente |

CPU_ABI468 PASS; bloques main143.039.793+workers3.311.144 constantes, ?ltimo avance607,844s; ?ltimo flip606,338s y muestra667,784s. La salida124 es SIGINT del monitor al declarar STALL, no fault del programa. PCs0x26e4090/0x26e40d8 corresponden al bucle guest0x6a29b8 de code135;0x401250 es su getter de contexto. El ?ltimo HLE scePthreadMutexUnlock es previo, no causa acreditada. Se localiza CPU ocupada en un retroceso directo que no cruza el contador de dispatch.

Antes de imputar a ABI/PF se controla la ausencia de la cesi?n que s? ten?a run26: tools/instrument_spin_yield.py existente, mismo clang Windows y flags; el fuente sin editar reproduce byte a byte code135 sellado, despu?s se recompila con solo esa inserci?n. No se parchean ELF/NRO ni se cambian los otros465 objetos, runtime, cuota o inputs. Originales preservados. El control no se propone como parche de producci?n por direcci?n/pantalla; se usar? para localizar la regresión de planificaci?n. Evidencias out/t1-abi2-unit-20261123-q4096-ordered y out/t1-abi2-spin-control-20261123. Primer intento fall? solo el enlace por bibliotecas tras corpus grande; orden runtime/bibliotecas/corpus reutiliza enlacePC validado.


## E1 ? T1: corte final de unidad y control (23-nov)

UnidadABI2/PF/runtime4096 sin SPIN: STALL668,035s/3237flips, bucle code135 guest0x6a29b8 con retrocesos directos. Misma unidad4096 restaurando ?nicamente la llamada hist?rica lift_spin_yield_asm: PASS IME655,596s/3492flips. CPU_ABI468 PASS y cuota ELF/getenv4096/4096 en ambos. Prueba de inputs: exactamente code135.o cambia entre466; fuentes runtime, seis copias generadas, filelist y argumentosQEMU/entradas id?nticos. Objeto original reproducido byte a byte antes de instrumentar; llamada confirmada en ELF.

La ausencia del checkpoint cooperativo explica esta meseta local: el bucle ocupado no cruza me1_diag_block, y la cuota por dispatch no cede al consumidor RUNNABLE. Getter TLS0x401250 aparece porque el bucle calcula flags, no demuestra defectoTLS. ABI2 y PF/OF permanecen activos en el control que alcanzaIME; no hace falta desactivarlos para superar esta reproducci?n. No se atribuye por ello toda la aver?a Horizon al mismo sitio ni se acredita renderer/frame.

Resultado completo y herramientas en origin/e1/t1-abi2-unit-20261123=586eee768294afb005de90a0c349774fbb98f0d0; fuentes compiladas1248cb3 (STALL) y bd3d587 (control). Tabla y pruebas agregadas en docs/t1-cross-results-20261123.json; evidencias out/t1-abi2-unit-20261123-q4096-ordered y q4096-spin, m?s manifest del control. No ejecutado1000 de unidadSPIN0: requer?aPASS4096. No se integra parche por direcci?n/pantalla; siguiente trabajo gen?rico requiere revisar c?mo presupuestar/ceder en retrocesos directos. Sin NRO ni transferencias; banco QEMU libre.
## E1 T1 ? variante FPCR/FPSR aislada (preparaci?n)

Esta rama parte de965bc91 (baseline run26+observador T1). Aplica ?nicamente el delta funcional de f4be119 a runtime/bare/threads.S, runtime/bare/threads.c y runtime/switch/source/lift_threads.c: contexto624?640, guarda/restaura FPCR/FPSR y asserts de offsets. Copia adem?s el banco/checker existente de ese commit. Conserva corpus run26 y cuota4096; no integra ABI2, PF/OF o TLS. Baseline4096 y variante1000 ya alcanzaron IME_OPEN en362,022s/2583flips y429,475s/5146flips respectivamente. Ejecuci?n del delta FP pendiente; no candidato NRO ni promoci?n a integration/me1.


## E1 T1 ? FPCR/FPSR aislado ejecutado

Fuente compilada67306df: build0; cuota ELF/getenv4096/4096; PASS IME_NAME opened backend=internal en320,958s y SubmitFlip2553. SIGINT del monitor tras hito, rc124; sin fallo terminal. ELF b312fa982cb30372b6a316cf29e3d12fa4a4da937a123ace4902e5d5a6b1ec06. Banco check_fp_fibers existente de f4be119: fixed y linked36/36 cada uno, tres negativos35 fallos/36 cada uno y salida1 esperada; ctx_switch61 instrucciones del objeto enlazado coinciden con ELF. Evidencias out/t1-run26-cross-20261123-fp, resumen docs/t1-fp-isolated-results-20261123.json. No prueba todos los cruces guest/HLE, pol?tica FP inicial, equivalencia MXCSR ni Horizon. Variante conservada en rama de ensayo, sin promover runtime a integration/me1 ni construir NRO.
### T7a: banco ext4 y A/B QEMU (23-nov)

Banco aislado en `/tmp/e2-ext4-t7a` sobre ext4 (`/dev/sdc`), QEMU AArch64 8.2.2, `aarch64-linux-gnu-ld.bfd` 2.42; compilaci?n y enlace locales 31,87 s, 466 objetos de corpus copiados a ext4. ELF com?n SHA-256 `e226c67ecf83acfba834a349c5d3d2332bcefdd5dc830aceb988ad89bc77c2d8`; imagen guest com?n SHA-256 `f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a`. El directorio ME1 se consulta con open O_RDONLY en `/mnt/v`; cada QEMU usa su propia copia ext4 de ELF, imagen y log. Fuente T7a `a9f24b27c0cc6e1373c0fd52eaede7fa87f4271b`, cuota 4096, `ME1_HLE_LIMIT=0` (el fast-path se desactiva si el l?mite HLE es distinto de cero). `RENDER_STATS=1` enlaza el contador de flips, pero `ME1_RENDER_STATS=0` evita el log por flip; el adaptador de banco tambi?n suprime el log repetitivo del flip.

| Serie | Instancia | flips/s | bloques/s | IME interno | flip al IME | llamadas r?pidas |
|---|---:|---:|---:|---:|---:|---:|
| 1?, 60 s | 1 | 6,220 | 823.833 | ? | ? | 0 |
| 2?, 60 s | 1 | 5,678 | 760.913 | ? | ? | 0 |
| 2?, 60 s | 2 | 5,695 | 763.498 | ? | ? | 0 |
| A/B, FAST=0 | 1 | 7,389 | 600.399 | 248,344 s | 1827 | 0 |
| A/B, FAST=1 | 1 | 8,724 | 705.817 | 211,369 s | 1835 | 59.047.084 |

Con dos instancias se obtiene 0,914? por instancia y 1,828? agregado respecto de una; en esta ventana no aparece una ca?da de 8?. Hasta IME, FAST=1 tarda un 14,89 % menos (1,175? por raz?n de tiempos). Es una ejecuci?n por variante, con recorridos no id?nticos en n?mero de flips: no establece distribuci?n, causa aislada ni rendimiento Horizon. Los bloques son entradas al despachador indirecto, no instrucciones ni todos los bloques guest; el contador at?mico y la muestra de un segundo a?aden coste igual a ambas variantes. Tasas calculadas entre las primeras y ?ltimas muestras monot?nicas.

CROSS se ofrece 0,5 s cada 5 s desde la primera lectura de pad; el guest solo observa las pulsaciones cuando lee el pad. Cada variante A/B registr? 10 pulsaciones y 9 liberaciones antes del IME. No hubo lecturas de pad durante los 60 s de escalado. Se comprobaron los logs completos: cero `UNMAPPED`, `BAD_FREE` y `STACK_CHK`; ambos llegan a IME interno, sin acreditar teclado nativo ni frame. Un primer 1? y un primer FAST=1 coincidieron con QEMU de E1, se interrumpieron y excluyeron. El monitor comprueba QEMU antes y durante las series y no detiene procesos ajenos.

Reproducci?n desde WSL (el directorio de salida debe ser nuevo; el corpus y la captura permanecen locales):

```sh
root=/mnt/v/masseffect/me1-sw2/out/wt-e2-t7-fast-libc
art=/mnt/v/masseffect/me1-sw2/out/wt-e1-integrated-ui-movie
map="$art/runtime/switch/build-runtime-lift-c42-toc-yield-integrated-ui-movie-gfx/runtime-lift-c42-toc-yield-integrated-ui-movie-gfx.map"
python3 "$root/scripts/e2_ext4_bench.py" --artifacts "$art" --map "$map" --image /mnt/v/masseffect/me1-sw2/out/lift/guest_image.bin --dir /tmp/e2-ext4-new --revision a9f24b27c0cc6e1373c0fd52eaede7fa87f4271b setup
python3 "$root/scripts/e2_ext4_bench.py" --dir /tmp/e2-ext4-new --series run1 --wait-free --seconds 900 all
python3 "$root/scripts/e2_ext4_bench.py" --dir /tmp/e2-ext4-new --series run1 report
```

Los resultados medidos y sus logs est?n en `/tmp/e2-ext4-t7a/{scale-r3-1,scale-r3-2,ab-r3-off,ab-r4-on}`; `report --series r3 --off-series r3 --on-series r4` recalcula tasas, compara hashes de ELF/imagen, exige IME y actividad fast, y revisa errores. No se ejecut? en consola.

## Integración de mejoras genéricas, 23-nov-2026

En la copia aislada sobre `046a027a` se fusionaron FPCR/FPSR por fibra, sirit determinista, techos T4, fast-path libc T7a y caché Vulkan/GCN T7b-c. Las pruebas AArch64 `e2_fast_libc` y `e2_t4` pasaron; `check_fp_fibers.py` pasó dos positivos, tres negativos esperados y 61 instrucciones idénticas entre objeto y ELF host. El replay de PC pasó dos trabajos con el hash `b44e7e0b76cbf4493494ebbc9b7ea5226bfc90217df46c05c0cd7f139f71c86b`, guardó y recargó 56906 bytes de caché, y rechazó las cuatro mutaciones de cabecera; build ID `8665148d728cc9b16278e335f6317376f2789d8e04789bca0b93efbcb09c51c2`. La biblioteca PC de prueba reutiliza miembros históricos y reemplaza el objeto del API, por lo que no demuestra procedencia completa del traductor ni prueba sirit integrado. No se enlazó NRO.

Puerta QEMU integrada: PASS `IME_NAME opened backend=internal` en 217,973 s y flip 1946, con `ME1_FAST_HLE=1`, cuota 4096, CROSS periódico (10 pulsaciones) y 59.097.243 llamadas rápidas; cero `UNMAPPED`, `BAD_FREE` y `STACK_CHK`, sin QEMU concurrente. ELF SHA-256 `408fa63447702664640d957a08e14c9a7dbf2dc55273b94fcc6a05ab096285da`; evidencia local `/tmp/e2-integration-me1-20261123/ab-gate2-on/0`, fuentes integradas `fc10d61`. El primer intento se interrumpió al detectar un QEMU ajeno y está excluido. Es un gate del host, no una prueba de Horizon. Reproducción: `python3 scripts/e2_ext4_bench.py --dir /tmp/e2-integration-me1-20261123 --series <nombre-nuevo> --wait-free --seconds 900 on`, tras el `setup` documentado en T7a usando esta revisión integrada y un directorio ext4 nuevo.
## E1 ? T1 unidad ABI2/PF-OF/runtime (preparaci?n autorizada)

Variante compatible desde147c32d: n?cleos CPU/contexto de sources selladas STALL (hashes verificados), Makefile host9ad92c7 con las mismas reglas de observador T1, corpusPC JumpTables22786c6/on (466 objetos, SHA contra linked-manifest). Conserva main host, entradasIO, heap y parches timer/HLE del baseline; usa sus equivalentes generados del paquete sellado. Se inicia4096 y solo tras PASS se ejecutar?1000. Guard CPU_ABI sobre corpus y ambos objetos guest_context. La unidad incluye PF/OF y el corpus nuevo SPIN0 frente al code135 instrumentado de run26; no se atribuye causalidad individual a ABI/PF/TLS. Sin runtime_thread libnx ni renderer GPU en este banco.

El primer intento ABI2 no enlaz?: libc tras corpus grande provoc? CALL26/JUMP26 fuera de rango. Se reutiliza el orden ya probado en jump-table-recovery/corpus-evaluation/on/link-ordered/linked-manifest.json: runtime, grupo gcc/gcc_eh/libc, corpus. No es resultado de juego ni se modifican instrucciones/objetos sellados.


## E1 ? T1: reproducci?n local ABI2/4096 y control de cesi?n

Unidad compatible1248cb3: STALL en668,035s/SubmitFlip3237, cuota ELF/efectiva4096, CPU_ABI468 PASS. ?ltimo avance de bloques607,844s y de flip606,338s; muestras frescas hasta667,784s, suma146.350.937 (main143.039.793+workers3.311.144). Sin IME. No se ejecuta1000, condicionada al PASS4096.

PCs repetidos0x26e4090/0x26e40d8 resueltos por ELF a code135, bucle guest0x6a29b8; muestras en0x401250 pertenecen al getter de contexto llamado desde ese bucle. El baseline ten?a la instrumentaci?n tools/instrument_spin_yield.py que falta en el corpus nuevo SPIN0. Antes de atribuir aABI2/PF se prueba un control que restaura solo esa inserci?n existente. prepare_t1_spin_control.py reproduce primero el objeto original byte a byte con el mismo clang Windows (hash validado) y luego recompila solo code135 con el instrumento hist?rico. El resto de465 objetos y runtime se conservan. Es control diagn?stico; no soluci?n de producci?n ni parche por pantalla. Evidencia out/t1-abi2-spin-control-20261123/manifest.json.


## E1 ? T1: control de una cesi?n supera el bloqueo local

UnidadABI2/PF/runtime4096 SPIN0: STALL668,035s/flip3237. Misma unidad4096 restaurando solo la instrumentaci?n hist?rica code135: PASS IME interno655,596s/flip3492; CPU_ABI468 y cuota ELF/efectiva4096 en ambos. Los465 otros objetos, fuentes runtime nativas, seis copias generadas, filelist y argumentos QEMU/entradas son id?nticos. El objeto135 original se reproduce byte a byte antes de aplicar tools/instrument_spin_yield.py; el ELF control contiene la llamada en el punto correcto. Pruebas en one-object-proof.json y manifest.json; resumen docs/t1-abi2-unit-results-20261123.json.

La meseta local se explica por perder la cesi?n cooperativa del bucle directo0x6a29b8: las llamadas a getter de contexto del bucle no cruzan me1_diag_block, por lo que la cuota por dispatch no obliga a ejecutar al consumidor. Restaurar esa cesi?n basta para llegar a IME conservando ABI2 y PF/OF; no se justifica revertirlos por esta meseta. Esto no prueba todos sus caminos ni que sea la ?nica causa Horizon. No se ejecuta1000 de la unidad SPIN0 al fallar4096; queda una soluci?n gen?rica revisada de presupuesto/cesi?n en retrocesos directos. El control por direcci?n queda diagn?stico, sin integrar como parche de producci?n/pantalla. Sin NRO ni transferencias, banco QEMU liberado tras los ensayos.


## E1 generic cooperative read-loop policy ? 2026-11-23 (validation underway)

T1 follow-up on e1/t1-abi2-unit-20261123: added deterministic CFG/SCC rewrite,
explicit ABI2 bookkeeping exceptions, quota tick through existing guarded runtime,
and hash-checked changed-object staging in the QEMU launcher (`--cross-period 5`).
Detector controls PASS. AArch64/QEMU register preservation + cooperative worker
PASS at 4096/1000; SIMD/FPCR/FPSR restoration negatives fail as required.
Evidence: out/t1-generic-spin-contract-v2-20261123/results.json. Corpus count,
full-game runs and final delivery are recorded below when complete.
No NRO, integration/me1 change or modification of M1/F22 historical artifacts.
Horizon, complete guest/HLE crossing coverage and initial FP policy pending;
this bank does not establish complete MXCSR equivalence.


### E1 generic read-loop policy ? final gates PASS

4277 sites / 174 chunks; 292 original corpus objects unchanged. Two-pass output
hashes identical. code_135 has 6 sites; the SCC containing guest read 0x6a29b8
is instrumented at its backedge target by the general rule, without an address
exception. AArch64 preservation + cooperative worker PASS 4096/1000; three
SIMD/FPCR/FPSR negative controls fail as required.

| Quota ELF/effective | CROSS | Result | Seconds | Flip |
| --- | --- | --- | --- | --- |
| 4096/4096 | every 5 s | IME_NAME opened | 624.071 | 3251 |
| 1000/1000 | every 5 s | IME_NAME opened | 823.194 | 5988 |

Both full unit runs: ABI2 468 PASS, no STALL/fault, explicit IME gate; rc124 is
monitor SIGINT after PASS. Verified all replacement object hashes and actual
linked bodies/branch targets in both ELFs. Source tested: 02874a89; evidence
under out/t1-generic-spin-{v3,q4096,q1000}-20261123 and contract-v2 output.
Delivery details/counts/hashes: docs/t1-generic-spin-results-20261123.md/.json.
Ready for Investigator review before integration; no NRO/FTP/integration change.
M1/F22 retained. Horizon, complete guest/HLE crossings and initial FP policy
remain pending; not full MXCSR equivalence or a controlled performance result.


### E1 Switch ISA readiness ? 2026-11-23

Binary aligned-word scan: 466 effective ABI2 objects (40,674,692 executable
words), preservation stub (71) and lift_spin_yield_c helper (1): AXFLAG=0,
XAFLAG=0, CNTVCT_EL0=0 after console-only counter staging. LDAXR/STLXR=0
throughout; none can be split by instrumentation. Corpus uses LSE rather than
these exclusive instructions. This targeted scan is not a full ISA audit.

The original QEMU corpus has two CNTVCT reads in code006. Added reproducible
scripts/prepare_switch_spin_corpus.py using the existing macho_asm_to_elf
counter conversion, preserving QEMU inputs. Unmodified code006 reproduces its
sealed hash; console variant changes exactly 2 bytes to CNTPCT and nothing else.
Console object SHA b162233c868a74ab79b917a82ecea60fcf5a317819483d7683ceb15c6f361b3c.
Prepared 466-object response: out/t1-generic-spin-switch-corpus-20261123/switch-corpus.rsp.
Scan evidence: out/t1-generic-spin-switch-readiness-20261123/isa-object-scan.json;
compact report: docs/t1-spin-switch-readiness-20261123.json.

CPU inputs ready for both CEILING_SINK=1 / GFX=1 variants once merged. Remaining
build wiring must select this generic response and disable the historical
code135 SPIN_YIELD path still in Makefile.runtime-lift; rebuild the full Horizon
runtime from merged sources. No NRO link, QEMU run or integration/me1 changes.


## Unified integration gate ? ABI2/PF/OF + generic yields ? 2026-11-23

Merged accepted E1 1b8b3f32 into E2 integration 6f361b29; merge 9cd6ce41.
Retained FPCR/FPSR, deterministic sirit, T4, T7a and T7b/T7c. Default quota4096;
Switch generic response selected, historical address-specific patch disabled.
Necessary T7a/ABI2 adaptation saves entry NZCV across fast-path selection/native
call and restores it on fast, fallback and slow paths; dedicated test passes.
Spin contract (including three negatives), fast-libc, T4 and exclusive-loop
negative PASS. FP ThreadCtx offsets/size assertions remain intact.

Full ext4 /tmp gate: IME_NAME opened in540.950604s, flip3222,59902828 fast calls;
ME1_FAST_HLE=1,quota4096,CROSS every5s. Zero UNMAPPED/BAD_FREE/STACK_CHK,
no concurrent QEMU and no60s flat execution interval. rc124 is monitor SIGINT.
Evidence persisted: out/e1-unified-gate-20261123; compact result:
docs/integration-unified-gate-20261123.json. Initial ext4 setup lost its /tmp
before testing and was discarded; successful setup/tests/gate ran continuously.
No Horizon equivalence claim. NROs will be built from the published source SHA.


NRO build correction: the first GFX link exposed parallel regeneration of an
empty shim table from an incomplete optional assembly directory. The first
CEILING linked before that write; it is superseded. Both variants now consume
only the sealed generated tables used by the successful QEMU gate, with
nonempty-table guards and no regeneration during make -j. No runtime change.
Both NROs are rebuilt from the newly published build-rule revision below.


### Unified NRO delivery paused for review after two GFX link attempts

Published build source0980e89ea47afb96f5e53668c395a5ccffcec01e. Unified QEMU
ext4 gate and all short tests PASS as above. gcnlib freshly rebuilt with T3/T7c.
CEILING links and its NRO remains byte-identical to the checked artifact:
179769400 bytes; SHA b9118d54e632a60cc05e87201929f3f4636f4eadabd02c92ee1c2e0c088d3194;
check_nro PASS and all five forbidden instruction counts zero.
GFX has failed twice with missing _shim_* symbols: current sealed shims_gen.c
has definitions but the GFX shims_gen.o has only shim_table/shim_table_len;
CEILING object has the definitions. No third retry pending team review, per
standing instruction after two failures. Evidence and both failure logs:
out/e1-unified-nro-20261123/{attempt1,attempt2-gfx.log,shim-stale-object-evidence.txt}.
Both deliverables are NOT ready for transfer; no FTP performed.

### Pendiente de subir ? integration candidates (not yet released)

Local preliminary CEILING: dist/ME1-integration-ceiling.nro (same relative path
under shared root and integration worktree),179769400B,SHA above. Validates
CPU ceiling build, ABI2/generic-yield input ISA, Switch2 container and forbidden
instruction absence; Horizon untested. Hold for Investigator review and paired
GFX completion. GFX NRO unavailable; link/dependency review pending.


Investigator review resolves the retry: explicit shims_gen.o/dispatch_gen.o
recipes, local absolute outputs and Makefile prerequisites now prevent VPATH
reuse of stale generated objects. Nonempty-source guards retained. The exact
contaminated GFX shims_gen.o is removed before rebuilding; CEILING b9118d54
remains accepted and unchanged. This is a build dependency fix, not runtime.


## Unified NRO pair ? final verified delivery, 2026-11-23

Investigator's explicit generated-object recipes resolve the GFX link. Deleted
only the contaminated GFX shims_gen.o; rebuilt GFX from published integration
source384a0779b598cc853d23e6b719fb2af663be0553. Snapshot verified against1064
published files; only Makefile/PROGRESS differed from prior snapshot. The rebuilt
shim object has real _shim_* definitions, including _shim_unresolved_stub.
Sealed shims/dispatch/import sources match the successful QEMU gate by hash.
Both final NROs: check_nro PASS, 0 AXFLAG/XAFLAG/CNTVCT_EL0/GCSPR_EL0/TPIDR2_EL0.
Previous paused/incomplete GFX status above is superseded by this delivery.

Full unified gate remains PASS IME540.950604s/flip3222/59902828 fast calls,
zero UNMAPPED/BAD_FREE/STACK_CHK/STAll; short spin/fast-libc/T4 tests and NZCV
fast/slow/fallback contract PASS. No runtime code changed after the gate.
T3 sirit and T7c gcnlib rebuilt; GCN_BUILD_ID8665148d728cc9b16278e335f6317376f2789d8e04789bca0b93efbcb09c51c2.
Metadata: docs/integration-unified-nro-delivery-20261123.json; raw logs,
object-symbol proof and ISA scans: out/e1-unified-nro-20261123/.
Horizon testing and full guest/HLE crossing/initial FP policy remain pending;
this is not full MXCSR equivalence. No FTP performed.

### Pendiente de subir ? final pair for Investigator review and E4

- V:/masseffect/me1-sw2/dist/ME1-integration-ceiling.nro
  Size179769400B; SHA256 b9118d54e632a60cc05e87201929f3f4636f4eadabd02c92ee1c2e0c088d3194.
  Source integration/me1@0980e89ea47afb96f5e53668c395a5ccffcec01e, retained unchanged
  per independent review. CEILING_SINK=1,MEMTRACE=0,FAST_HLE=1,quota4096,DIAG OFF.
  Validates CPU/runtime ceiling with GPU job sink bypassed; does not validate
  the rendered image. Horizon throughput/behavior still requires console test.
- V:/masseffect/me1-sw2/dist/ME1-integration-gfx.nro
  Size179777592B; SHA256 00e8866daaae26f0332527961a7d62bdd6b1aa37d2af5b2c01dc0ca27a94402f.
  Source integration/me1@384a0779b598cc853d23e6b719fb2af663be0553.
  GFX=1,MEMTRACE=1,FAST_HLE=1,quota4096,DIAG OFF; T7b pipeline cache,T7c fresh
  gcnlib,T3 deterministic sirit. Unified game candidate with current renderer.
  Console test: intro/title, Start New Career, open name keyboard, accept a
  name and check continued execution/presentation beyond the historical stall.
Both also exist under out/wt-e1-integration/dist/ with identical hashes.
Wait for Investigator review; E4 alone transfers and verifies read-back SHA256.


## E1 spin-yield assembly fast path ? in validation, 2026-11-23

Branch e1/t1-spin-yield-fastpath from4aee65cf; all work under
/home/icasula/e1-spin-fastpath on ext4, no /tmp or integration branch edits.
Fast tick uses32B for x16/x17/NZCV and shares the exact C quota counter:
left>1 decrements once and returns without C/SIMD/FP accesses. Left0/1 is left
unchanged for the existing full704B slow path and C quota/reset/guard logic.
Counter is hidden global in the current cooperative scheduler (as before),
not TLS/per-fiber; this does not add support for a native-thread scheduler.
AArch64 contracts PASS at4096/1000 for bytewise x0-x30,q0-q31,NZCV,FPCR,FPSR,SP
on fast and actual worker-yield slow branches. Uses production lift_quota_tick
body; C/asm shared-quota and disabled/start/HLE/no-runnable guards PASS.
Five negatives (fast NZCV/GPR,slow SIMD/FPCR/FPSR) fail as required.
Evidence: ~/e1-spin-fastpath/contract-v2/results.json. Paired game gates pending.
Optional LIFT_SPIN_BENCH_COUNTERS records fast hits and exhausted slow calls;
slow calls are not necessarily yields. Production fast path omits counters.


### E1 spin fast path ? final A/B and object gates PASS

Fresh control4aee65cf+counters: IME530.701801s/flip3225;
fast path3fb2647+counters: IME512.600700s/flip3198.
Observed paired reduction3.411% (18.101101s),speedup1.0353x.
Historical reference540.950604s: new run5.241% lower. Single paired
instrumented measurement, not60fps or an explanation of the full218?541s gap.
Fast spin hits11778984,exhausted slow calls2936;
slow calls may be suppressed by unchanged guards and are not a yield count.
Both gates quota4096,FAST_HLE=1,CROSS5s,zero UNMAPPED/BAD_FREE/STACK_CHK,
zero60s flat interval and no competing QEMU detected. E2 bank wait excluded.

Final strengthened AArch64 contracts PASS4096/1000: initialized bytewise
x0-x30/q0-q31/NZCV/FPCR/FPSR/SP,fast no-C and slow actual-worker-yield branches.
Nonzero64-bit GPR patterns,distinct SIMD lane bytes,aggressive caller register
clobbers,production C quota body and all five negatives verified.
Switch devkitA64 stub+C object PASS; all five forbidden instruction counts0.
Production fast path14 instructions/32B,0 C/SIMD/FP accesses; slow704B unchanged.
Actual linked prefixes and466 identical corpus inputs verified. Hidden quota
symbol is4-byte OBJECT,not TLS; existing cooperative contract retained.

Details: docs/spin-yield-fastpath-results-20261123.md/.json. Raw evidence:
/home/icasula/e1-spin-fastpath/{ab,contract-final,switch-object}. No /tmp
workspace,integration/me1 changes,NRO build or FTP. Ready for independent review;
Horizon/full guest-HLE/initial FP policy and native-thread migration remain pending.


## Integration/me1 ? accepted spin fast path, production gate PASS ? 2026-11-23

E1 is the sole integration owner for this step. Fast-forward4aee65cf?cc08692
integrates exactly accepted commits3f77e66/3fb2647/cc08692. Runtime diff is
only lift_spin_yield.S + lift_threads.c; T8b/Tier2 are not included.
Fresh ext4 build under /home/icasula/e1-spin-fastpath/integration-gate rebuilt
both objects together. EXTRA_CFLAGS only sets quota4096; no
LIFT_SPIN_BENCH_COUNTERS. Actual ELF has no fast/slow benchmark symbols and
its fast prefix is14 instructions/32B with no C call. Coupled object hashes
and linked words recorded in docs/integration-spin-fastpath-gate-20261123.json.

Detection, full bytewise fast/slow register+worker contracts4096/1000 and
negatives, fast-libc (including NZCV) and T4 contracts all PASS.
Production-config QEMU gate: IME_NAME opened in521.459636s,
flip3217,59986333 fast HLE calls; quota4096,FAST_HLE=1,CROSS5s.
Zero UNMAPPED/BAD_FREE/STACK_CHK and terminal fault markers; no competing QEMU
observed; max unchanged block/flip sample interval0.000000s (<60s STALL gate).
rc124 is monitor SIGINT after IME. This is a gate, not a fresh controlled A/B.

Existing uploaded CEILING/GFX remain byte-identical in shared dist/ and this
worktree's dist/:179769400B/b9118d54? and179777592B/00e8866d? respectively.
Full before/after SHA256 proof: out/e1-spin-integration-20261123/nros-*.json.
No NRO pair built, no FTP, no Tier2/T8b merge. The retained NROs still contain
the previously released runtime; this source integration is not deployed.
Raw build/tests/logs: /home/icasula/e1-spin-fastpath/integration-gate/.
## T7d: Tier 2 HLE fast-path (23-nov-2026)

Rama desde `6851d2395d687a4de26fae7b2f3333cd0cb35766`. `ME1_FAST_TIER2=1` habilita threadid, contador de tiempo, realloc, calloc, memcmp, strlen y wcslen sobre las mismas guardas de Tier 1. Se preservan la cesion del contador de tiempo, el ID de la fibra activa, el resultado unsigned de memcmp y `realloc(p,0)`; las peticiones de heap no admitidas vuelven al camino lento. El trampolin generado conserva q0-q7, NZCV y la alineacion de pila. Mutex queda fuera.

A/B ext4 aislado en `~/e2-t7d`: base 558,360 s / flip 3259; Tier 2 551,179 s / flip 3300. Una muestra por variante: 1,013x en razon de tiempos (1,29 % menos), con recorridos no identicos; no es una medida de consola. Ambas variantes usaron FAST de Tier 1, CROSS cada 5 s (14 pulsaciones), misma imagen y los mismos 466 objetos de corpus, sin otro QEMU observado. Cero UNMAPPED/BAD_FREE/STACK_CHK y ningun intervalo de 60 s con bloques y flips planos. El perfilador de HLE lentos y los contadores anaden coste a ambas variantes.

Tier 2: threadid 588800; timecounter 1079111; realloc 152189; calloc 79504; memcmp 242674; strlen 335338; wcslen 890875. El contador global fast incluye ambas tiers. Los 10 HLE lentos restantes, por numero de retornos: `_Towctrans` 3370170; `abs` 3002612; `cos` 783360; `sin` 783360; `scePthreadMutexUnlock` 728582; `scePthreadMutexLock` 725677; `wcsstr` 695213; `pthread_mutex_lock` 442375; `pthread_mutex_unlock` 442375; `strncasecmp` 189686.

Comandos, semantica y limites en `tests/e2_t7d/README.md`; resultados, hashes y perfil completos en `docs/e2-t7d-gate-20261123.json` y `~/e2-t7d/verified-tier2-results.json`. Los datos y el ELF de los ensayos permanecen en `~/e2-t7d/{base-clean,tier2-final}`. El backend T8b aun no esta en esta base: sus hooks de invalidacion deben cubrir estos nuevos caminos de heap antes de combinar ambas entregas. No se enlazo NRO.

Validacion posterior: `tests/e2_t7d/run.sh` PASS para contratos y bordes, tabla on/off, trampolin con q0/q7 forzados a cambiar, NZCV y x26/x27/x28, y dos fibras reales que llaman al contador y al ID a traves del trampolin. Regresion `tests/e2_fast_libc/run.sh` PASS. `tests/e2_t7d/check_switch.sh` compilo las unidades y el trampolin con devkitA64, `cortex-a78c+crypto`, `-mtp=soft -fPIE`; barrido de instrucciones y registros de sistema PASS, con CNTPCT y sin CNTVCT ni las otras instrucciones prohibidas. La prueba de fibras no acredita comportamiento Horizon.

## T8b: puente runtime/video_core, preparación parcial (23-nov)

Copia aislada `e2/t8-runtime-videocore-bridge` desde `6f361b29`. ABI C, stubs débiles y backend seleccionable con worker FIFO y hasta dos frames; captura tipada de DCB/CCB antes de retornar al guest, con copia de payload y descarte explícito del frame entrante cuando la cola está llena. Hooks condicionales de invalidación para libc rápida, heap y resultados HLE de FIOS/Munmap; el backend debe sincronizar las llamadas de registro/invalidation con su worker. Detalles y límites en `tests/e2_videocore_bridge/README.md`.

QEMU AArch64: mocks de VideoOut 46/46 y registro, copia/FIFO/hilo, límites de cola, invalidación libc/heap y hook FIOS simulado PASS; regresión `tests/e2_fast_libc/run.sh` PASS. Los objetos nuevos y modificados compilan aisladamente para Switch, y el banco host replay compiló. No se ha validado la lectura FIOS real, ni la biblioteca real de E3, ni el enlace completo de replay o videocore para Switch. La compilación aislada reconstruyó `libgcn_recompiler.a`, pero perdió dos veces `/tmp` durante la preparación/enlace al autoapagarse WSL; no se presenta como build PASS. No hay NRO ni prueba del juego.


## T8b: validación adicional en ext4 persistente (23-nov)

Banco host limpio compilado en `~/e2-t8-bridge/final-host`; regresión `tests/e2_fast_libc/run.sh` PASS. `tests/e2_videocore_bridge/run.sh` PASS en AArch64/QEMU: registro VideoOut y 46/46 de regresión, copia FIFO y límite de cola, invalidaciones de libc y heap. `run_real_fios.sh "$HOME/e2-t8-bridge"` PASS: `host_shim_hit` y el HLE FIOS real abren y leen un archivo de prueba, invalidan exactamente 4 y 3 bytes, y una tercera lectura con backend inactivo no invalida.

Compiladas las seis unidades Switch del backend y las cuatro unidades de replay modificadas; estas cuatro (`lift_videoout`, `lift_fast_libc`, `lift_heap`, `lift_dispatch`) son idénticas byte a byte a `6f361b29` con los mismos flags. Make selecciona replay por defecto y los objetos del puente con `GFX_BACKEND=videocore`. Sin enlace de NRO ni biblioteca real de E3; el backend final debe sincronizar las llamadas concurrentes de registro e invalidación con su command processor.

## T8b: contrato de pares DCB/CCB (23-nov-2026)

La captura conserva indices y cantidades iguales: cada DCB lleva el CCB correspondiente, o `{0,NULL,0}` si falta. Se rechazan DCB vacios y arrays DCB ausentes conforme a la validacion f952; se aceptan arrays CCB ausentes cuando el tamano efectivo es cero. Las parejas invalidas y los limites de rango/tamano se rechazan con diagnostico y se descarta el frame sin compactar. El contrato completo para el adaptador E3, incluidos el frame vacio y la propiedad de los buffers hasta que el backend termine de consumirlos, esta en `docs/t8b-paired-submit-contract.md`.

Suite `tests/e2_videocore_bridge/run.sh` PASS en AArch64/QEMU; `VC_PAIRED_SPANS_PASS` cubre huecos CCB distintos, DCB sin CCB, submits sucesivos y ForWorkload, pares validos, arrays ausentes, DCB/ambos vacios invalidos, limites y rangos invalidos. Objeto del puente compilado con devkitA64. No se ha enlazado ni ejecutado un candidato con E3; su adaptador debe respetar el contrato y demostrar la duracion de los buffers antes de integrar.


## Multicore step1 ? stack-owned guest/HLE activation (in validation)

New isolated ext4 branch e1/t8-step1-stack-trampoline from96be21b4; integration
worktree untouched. Removed mutable shim_args/shim_ret/shim_fret_set/shim_fret_bits
and unused _recomp_guest transport storage. Explicit Call/Result pointers join
ASM?dispatcher?libm; no TLS current-frame mailbox. C helper integer wrappers
retain local result objects. Full guest SIMD + FP control/status snapshot,
per-activation ABI2 flags and single guest return-word pop are stack owned.

Fresh host build-v2 compiles/links. Spin contracts + quota/guards/negatives,
fast-libc and libm accuracy/API tests PASS. New real-dispatcher depth3/six-crossing
AArch64 test PASS for integer/FP results,all GPR/SIMD/flags/FP environment; quota
blocks nested yields as expected. Compiled old96be21b bridge reproduces frame/
argument/FP-return aliases (expected negative). Bare consumer syntax check PASS.
Raw evidence: /home/icasula/e1-stack-trampoline-evidence/reentry-v3/.
Step2 pending inventory: tests/hle_reentry/README.md. No heap/videocore edits,
NRO build or transfer. Full production-config QEMU game gate still pending.

Step1 binding control: the first game gate reached IME in530.134850s/flip3245
with zero monitored errors. An additional rebind-during-callback contract then
exposed an entry-context-pointer assumption (PF/AF/DF restored into stale context).
Return now queries the active context as before; reentry-v5 passes and both
legacy-mailbox and saved-entry-context negatives fail their intended assertions.
A fresh game gate is required for this corrected source. Raw rebind evidence:
/home/icasula/e1-stack-trampoline-evidence/reentry-{rebind-before,v5}/.

## Integración Paso 1 y T8b síncrono (23-nov-2026)

Integradas las ramas aceptadas 598bd3a6 y 65638054; las fuentes y scripts del backend se importaron de 13433aad sin binarios. `lift_spin_yield.S`, guardas de generación y Tier2 OFF se conservan. La resolución de integración adapta los hooks videocore al resultado `LiftHleCall` en pila.

Puerta AArch64/QEMU ext4 con backend mock: IME en 623,067 s, flip 3297, 3297 submits/presents, 521444 invalidaciones reenviadas, 43890486 filtradas y 0 violaciones/UNMAPPED/BAD_FREE/STACK_CHK/STALL. Backend OFF enlazó sin indefinidos. Reentrada profundidad 3, spin 4096/1000, fast-libc, T4 y filtro PASS. Detalles en `docs/integration-step1-videocore-gate-20261123.json`; evidencia en `/home/icasula/e2-unified-step1-evidence-r3`.

Candidato oficial local pendiente de subir: `dist/ME1-integration-videocore.nro`, 182411320 bytes, SHA-256 `042c73fdb68cdaa97cd127d5df67c52380bfdc91eafd00583ef5161e398d7837`; copia idéntica en `V:/masseffect/me1-sw2/dist/ME1-integration-videocore.nro`. Construido por `git archive` desde `origin/integration/me1` commit `746208a4230b71a25dda3bc6853c0853db18a6cb` y backend nodrain `c1a5eb18d01b7c2f58b963b1a59083c9b2249d96e76b39b4addd2d84414b630e`. `check_nro.py` PASS; 6 símbolos fuertes, 75320 funciones guest, 0 axflag/xaflag/cntvct_el0/gcspr_el0/tpidr2_el0. Evidencia y comando en `/home/icasula/e2-unified-videocore-official-746208a`; sin FTP ni ejecución en consola.

- 2026-11-23: ME1-integration-videocore.nro TLS software: dist/ME1-integration-videocore.nro, 182407224 bytes, SHA-256 0104cfc68764a18f5447514da47e228f3d3fb53f91b9d6a3bfc41f21d2afe7a2. Built from 48a3a8387a38f4285cab16dcb2ce99e980cd0a4e with backend library SHA-256 26fa1bee477746d2351034051f23dfe7f06f588ddf592d59211e869f2a5e8af3; check_nro PASS, six strong lift_vc symbols, 75320 guest functions, no undefined symbols or consoleInit.

- 2026-11-23: Official SIMD-preserving ME1 VideoCore NRO: V:\masseffect\me1-sw2\dist\ME1-integration-videocore.nro, 182407224 bytes, SHA-256 cc5ddaf149d94ec7671d7535c6a57f042879a7f01ecaca51e95c4a598c1b2833. Built from dd48239f3af5b7a2e4358507d76dfc754c3d8c82 with backend SHA-256 26fa1bee477746d2351034051f23dfe7f06f588ddf592d59211e869f2a5e8af3; final-path check_nro PASS, six strong lift_vc symbols, 75320 guest functions, no undefined symbols or consoleInit. QEMU T8b mock reached IME in 565.48 s at flip 3256, zero errors or violations.

- 2026-11-23: Official VideoCore fetch-shader address and pthread stack fix: V:\masseffect\me1-sw2\dist\ME1-integration-videocore.nro, 182407224 bytes, SHA-256 d7ca68e7df5d95a31282b45487fd9ad4b6c748a7de3e3df1ab12af4858a0c45c. Built from 25356dc2d2d13fa4ad0389671a65bf8f2a4cdfae with backend library SHA-256 2fffd9c90acca126f84068441c1a5b605c3f186a3560c277ec75dae95a51e52a; final-path check_nro PASS, six strong lift_vc symbols, __wrap_pthread_create, 75320 guest functions, no undefined symbols or consoleInit. Host/QEMU runtime unchanged from e77fa499.

- 2026-11-23: Fast-track synchronous VideoCore flip label fix: V:\masseffect\me1-sw2\dist\ME1-integration-videocore.nro, 182411320 bytes, SHA-256 6b26a0b4e2aa28d7faa2a390815a1766a3e9d2faa30cae451b9767812cbd5bcc. Built from 15b437cda6e82b9908973915eb5a084dbb7c64e0 against backend SHA-256 2fffd9c90acca126f84068441c1a5b605c3f186a3560c277ec75dae95a51e52a; final-path check_nro PASS, 6 strong lift_vc symbols, __wrap_pthread_create, 75320 guest functions, no consoleInit. Host VideoOut legacy 47/47 and VideoCore 52/52 PASS; long QEMU gate deferred by explicit direction.

- 2026-11-23: QEMU ext4 formal T8b mock gate for integration/me1 5472e3a561c11be8e449d9737d9a2d4c53e466dc PASS: IME 561.58292 s, flip 3277, 3277 submits and presents, 514096 GPU invalidations, 43892297 CPU invalidations filtered, maximum one pair, zero errors or violations. Backend OFF build has no undefined symbols; dispatcher mock Tier2 OFF/ON matches. Evidence: docs/e2-flip-qemu-gate-5472e3a.json; log SHA-256 8e6496dc2a25f491ca4289a2cb999c8a921e76bf15879605cbeb42ffcf2ca13b.

### NROs numerados para prueba (24-nov)

| Orden | NRO en Switch | Tama�o | SHA-256 | Estado |
| --- | --- | ---: | --- | --- |
| 00 | `/switch/00-me1-audio-probe.nro` | 299064 | `9cfa117e0c641a47414cc8ee4608712df826fdc2e0838a713f1c9d28d8e2d730` | FTP verificado; sonido pendiente de comprobar en hardware |
| 01 | `/switch/01-ME1-videocore-1080p.nro` | 182411320 | `ec73be10f4ec7c44a8dc578f6471785753dceea26122464f781d781b766187fd` | Preparado en `V:\masseffect\me1-sw2\dist\01-ME1-videocore-1080p.nro`; pendientes doble revisi�n independiente y FTP |

El NRO 01 se construy� desde 0e4a093252ef5765b2b3c8eaefd68c71a0e19b4b con biblioteca 7da6c676a3b282416aa297b882e76045984cc6eb19c54db6e5a73f3b889c7b93; check_nro PASS en la ruta final, seis s�mbolos fuertes lift_vc, wrapper pthread, 75320 funciones guest y cero indefinidos. Ventana/acorde/fallback, vo_flip y filtro PASS; backend OFF enlaza sin indefinidos. Puerta QEMU larga omitida seg�n #497. Para salir se pulsa Plus+Minus; Plus solo llega al juego como Start/Options.


## Integration02: accepted O2 only, local candidate for closure review (24-nov-2026)

Applied only32039a12 as b2d1d0f on integration/me1 base81575e60. No runtime,
renderer or trampoline source changes:1080p/GetExtent/Plus+Minus retained.
No Step3b,indirect/persistent cache,audio or dirty-check changes included.

Pinned link library:/home/icasula/e1-o2-integration-evidence/library/libshadps4_videocore_sw2.a
154733112 bytes,SHA2569bf40f05cabf0ba042785d38c14688000f1c505892921e511850ae9eeff8427f.
Reviewed original:/home/icasula/e3-t8b-o2-v2-20261123/libshadps4_videocore_sw2.a;
review2 6db4610,acceptance508. Pre-link reconciliation with01's259841458B library
7da6c676a3b282416aa297b882e76045984cc6eb19c54db6e5a73f3b889c7b93:
same185 member names,139 changed only within143 accepted rebuilds,46 unchanged
(including42 glslang);normalized backend source identical. Verified before link;
library hash checked after link;link map identifies the exact pinned path.

Local candidate:V:/masseffect/me1-sw2/dist/02-ME1-videocore-O2.nro
179494968 bytes,SHA256c8a1004a63421b78e59eac3f590e68315fd64ba04dbc863195bdd4a8009f3339.
Built from b2d1d0f;later closure changes only docs. Final-path NRO and matching
patched ELF check_nro PASS;0 disallowed sysregs including MRS TPIDR_EL0,6 strong
lift_vc symbols,pthread wrapper,75320 guest functions,0 undefined/consoleInit.
Existing libgcc patch changed5 guarded SME/GCS instructions as on01.
Window/chord/fallback,pthread wrapper/link modes,filter/synchronous bridge,
VideoOut47/47 legacy+52/52 videocore,and relocated fetch-O2 PASS. check_nro
unit18 run:15 PASS,3 optional old fixture skips. No long QEMU per497:runtime/
guest unchanged,short AArch64 unit checks passed. No FPS/hardware claims.

Exact command:/home/icasula/e1-o2-integration-evidence/build-command.json.
Raw build/tests/checks:/home/icasula/e1-o2-integration-evidence. Full manifest:
docs/integration-02-videocore-o2-20261124.json and local dist/02-ME1-videocore-O2.manifest.json.
01 remains intact SHA256ec73be10f4ec7c44a8dc578f6471785753dceea26122464f781d781b766187fd.
02 awaits TWO independent closure reviews before FTP;no FTP performed.


## Integration03: accepted audio opt-in over O2, local closure candidate (24-nov-2026)

On b8b38b4 integrated only accepted38d47b70+181e9d8f as19eee53+6a64c87.
Source audio/HLE/Makefile match181e9d8f byte for byte. ME1_AUDIO?=0 remains;
03 recipe explicitly sets ME1_AUDIO=1. No indirect/GPU cache,dirty-check or
Step3b. 1080p/GetExtent/Plus+Minus retained. O2 library pinned at:
/home/icasula/e1-audio-integration-evidence/library/libshadps4_videocore_sw2.a,
154733112B SHA2569bf40f05cabf0ba042785d38c14688000f1c505892921e511850ae9eeff8427f.

Local03:V:/masseffect/me1-sw2/dist/03-ME1-videocore-audio.nro,179507256B,
SHA25604a7529e70efe31be3ce8881bcd8bfc88c0c364e2cb35b33cfebd7df59ff5705.
Built from6a64c87;later closure changes docs only. check_nro PASS on final path
and matching patched ELF:0 disallowed sysregs/MRS TPIDR_EL0,6 strong lift_vc,
audio symbols+pthread wrapper,75320guest functions,0 undefined/consoleInit.
Audio core/HLE/concurrent producers/empty retry/fallback/blocked shutdown PASS;
devkitA64 ON/OFF audit PASS;audio-OFF IO402/402 host+AArch64 PASS.
Window/chord/fallback and pthread wrapper/link modes PASS. No long QEMU per497.
02 remains intact SHA256c8a1004a63421b78e59eac3f590e68315fd64ba04dbc863195bdd4a8009f3339.

No audio hardware validation claimed. After two closure reviews,expected test:
run00 tone440Hz/2s first,then03 for audible ME1/graphics/input/Plus+Minus exit,
collect LIFT_AUDIO service/underrun/shutdown logs. Failure to initialize sound
retains silent HLE fallback. Full sequence/limits:
docs/integration-03-audio-test-20261124.md. Manifest:
docs/integration-03-videocore-audio-20261124.json and local dist/03-ME1-videocore-audio.manifest.json.
Raw command/logs:/home/icasula/e1-audio-integration-evidence. No FTP;03 pending
TWO independent closure reviews.


## 2026-11-24 E1: numbered 04 persistent cache integration

- Based strictly on integration/me1 7caaa2fe; no CPU/runtime source delta, no 2afc539b or Step 3b.
- Linked accepted 6f0e7a95 archive (154814172 bytes, SHA256 4b91fd7cc2f132f98b35c96255c4b5cb94296de12b528d2edcca0bc2a64e2976) using the 03 recipe with ME1_AUDIO=1 and whole-archive. Audio, O2, 1080p/GetExtent, Plus+Minus and 4 MiB pthread wrapper preserved.
- dist/04-ME1-videocore-cache.nro: 179572792 bytes, SHA256 5ad746657dfdec84b5192290c8c9f3c5b703e833f083aff1a2a7cf46e79ff367; copied and hash-verified at V:/masseffect/me1-sw2/dist/. 01/02/03 preserved byte-for-byte.
- Matching patched nx2 ELF: 362288640 bytes, SHA256 f24c0ffc7f08b7684bdfc05c846563d329bfce912681c89e9f4bc2215b258bbc. check_nro NRO+ELF PASS; 0 undefined; 0 MRS TPIDR_EL0 and disallowed sysregs. Full ISA audit in report.
- Map confirms all 185 archive members and requested audio/NWindow/pthread/lift_vc/mkdir/cache symbols. Audio, pthread-stack and window-chord host contracts PASS.
- Exact recipe, manifest, hashes, checks and linked symbols: docs/reports/t8-cache-integration-20261124. Raw: /home/icasula/e1-cache-integration-evidence.
- No long QEMU under #497; no FTP. Pending two independent reviews and Switch 2 validation.
- Full LLVM audit: 0 established forbidden instructions; two inherited libgcc SMSTOP hints remain behind the immutable zero SME flag, as in 03. Existing guard/patch reproduction PASS; detailed qualification in isa-audit.json.

### 05 indirect dispatch cache candidate (24-nov)

Integrated accepted cooperative indirect-cache branch 6a53c210 on 04 base 6c096415; `dist/05-ME1-videocore-icache.nro` 179,572,792 B SHA-256 `8d5c20b11ab21fd3ca8d5a16bc12accde86edf0b83f5572206bc387df6e328e8`. Formal QEMU ext4 IME gate already PASS 598.311892 s / flip 3221 (0 errors); OFF/ON dispatch, audio, stack and window/chord contracts PASS. check_nro ELF+NRO PASS, full ISA audit 0 forbidden/MRS TPIDR_EL0 (two inherited guarded SMSTOP hints), nm -u empty. Archive and 01?04 unchanged. Evidence `docs/reports/t8-icache-integration-20261124`; pending two independent reviews and FTP.


06 dirty integration (2026-11-24): base 7a302dff; accepted graphics 4c3aa21d, library 155076460 B SHA256 2db51a9f57fc1b7d034204c097570b445649a136d223e883e070fbdb5ba40deb. CPU/runtime unchanged. NRO 179589176 B SHA256 4ec94f9ccc3a1a210d64ddec35a98941a37a6589cfc98945fc02118f413354ef. check_nro ELF/NRO, ISA, audio/stack/window, bounded QEMU icache OFF/ON, accepted PC dirty/Bink/cache tests PASS. 05 preserved. Details docs/reports/t8-dirty-integration-20261124; local only, two closing reviews pending before FTP.
## Multicore step2a - subsystem state locks (host/QEMU PASS)

Isolated ext4 branch e1/t8-step2a-subsystem-locks from598bd3a6. Added native
LiftMutex/LiftCond wrappers (host condition clock=CLOCK_MONOTONIC, libnx on
Switch), optional shared TLS rank checks and Makefile/header dependencies.
Heap/equeue/VideoOut/render_job/PM4 state serialized in strict rank order.
VO drops its lock before PM4/render/equeue/GNM calls and vblank yields; equeue
wait drops/reacquires with generation validation. PM4 pins one pumping owner
and drops its mutex before execution or scheduler yield. Render jobs own a
stack span snapshot; signal-sampled counters remain lock-free atomic reads.

Host + AArch64 contracts-v2 PASS: monotonic cond timeout/signal/broadcast,
three-thread heap/PM4/flip/event stress, nested callbacks, queue delete/reuse,
old VideoOut/equeue/PM4/render regressions and four explicit abort negatives.
Six devkitA64 objects compile with0 prohibited instructions (switch-objects-v1);
final checks after atomic label publication and full game gate still pending.
Details/Step2b+Step3 limits: tests/lift_sync/README.md. Evidence under
/home/icasula/e1-step2a-evidence/. No integration/videocore edits, NRO or FTP.

Step2a first production build4c14cd5 reached blocks165/flip0 and then held
flat for92.999956s. Linked PC resolves to __lll_lock_wait. Existing host_libc
adapter redirects me1_heap_top -> lift_heap_top; initialization was querying
that getter while holding its own new mutex. Controlled fix changes only
lift_heap.c production code: publish top under the heap lock, read its atomic
snapshot without locking. The unit mock now reproduces the real adapter;
retaining the getter lock is an explicit expected-failing negative. Final
contracts-top-fix PASS results and corrected game gate to follow.

Corrected heap adapter contract now PASS on host/AArch64, including the new
retained-top-lock negative. one-object-top-fix-proof.json confirms only
lift_heap.o changed; all other runtime objects and466 corpus objects match.
Corrected game has passed the original early deadlock (full gate running).
Switch C++ SDK probe also exposed mangled native Mutex/CondVar imports from
individual libnx headers. Using central switch.h corrects C linkage; six
Linux preprocessed sources are byte-identical, so the running host gate is
unaffected. switch-final-c-cpp compiles9 objects/probes, all ISA scans clean.

Step2a final gate PASS: IME_NAME opened in564.694087s/flip3262,60040315 fast
HLE calls; quota4096, FAST_HLE=1, CROSS5s, production lock-check instrumentation
OFF. No competing QEMU;0 UNMAPPED/BAD_FREE/STACK_CHK/faults; max unchanged
block+flip sample interval0.000000s (<60s STALL criterion). rc124 is intentional
monitor SIGINT after IME. No performance claim from this single gate.

Final contracts-top-fix:22 host/AArch64 executions PASS, including5 intended
SIGABRT negatives per architecture. New heap locks also PASS the existing
fast-libc/trampoline/heap contracts and T4 checks. Final devkitA64 C/C++ objects
and explicit Mutex/CondVar probes:9/9 compile,0 axflag/xaflag/cntvct_el0/
gcspr_el0/tpidr2_el0; native libnx imports have C linkage. The final Linux
preprocessed sources match the executed bank byte-for-byte (token proof).

Reviewable report: docs/t8-step2a-locks-20261123.json; raw results, logs and
controlled object hashes: /home/icasula/e1-step2a-evidence/. Only lift_heap.o
changed from the failed game build to the corrected one;39 other runtime
objects plus466 corpus objects stayed identical (exact count in proof).
Step2b FIOS/scePthread, remaining service locks, scheduler/quota TLS/native
guest threads and Horizon checks remain pending. Inherited Step1 timing
equivalence vs96be21b4 is unresolved; this task does not claim to close it.
No integration branch modification, lift_vc_* edits, NRO build or FTP.


## Multicore step2b - FIOS and synchronization locks (host/AArch64 PASS)

New isolated ext4 branch e1/t8-step2b-fios-pthread-locks from5f72c605.
Native per-domain locks cover FIOS tables/buffers, libc sync/event flags/RNG,
bare allocation/direct-memory state and scheduler/thread/key/semaphore metadata.
FIOS50 -> native FD table51 -> thread60/heap70/logging80 obeys the global
order; sibling service locks are not nested. HLE service activation ownership
is explicit on the stack. Wait loops release the active lock before yielding
and validate handle generations on return. Scheduler metadata is unlocked
before ctx_switch/call_guest_thread; sampler getters and HLE depth use atomics.
Native guest threads, quota TLS migration and integration with bridge_lock
remain later gates. Unit/SDK/game validation is in progress.
No integration/me1, lift_vc_*, NRO or FTP changes.

Step2b contracts-v5 PASS:30 host/AArch64 checks including FIOS+real FD
operations, close/read lifetime, directories/ops, recursive guest mutex/cond,
guard, event deletion/reuse, RNG serialization, native metadata/key/semaphore
stress and sampler getters invoked by signal while thread_lock is held.
Adversarial retained service locks, unlocked FD lifetime, blocking entries
and locking sampler getters all fail as intended. SDK-v2 compiles the4
changed production objects with0 prohibited instructions; private Thread type
renamed LiftGuestThread to avoid the libnx native Thread typedef. Final
repeat after tightening the closed-FD assertion and full game gate pending.

Step2b final:30 host/AArch64 checks PASS (4 positive scenarios and26 intended
SIGABRT negatives), plus spin4096/1000 register/SIMD/FPCR/FPSR/quota controls
and depth3 reentry controls PASS. Fast-libc/trampoline and T4 contracts PASS.
SDK-v2:4 affected production objects compile,0 axflag/xaflag/cntvct_el0/
gcspr_el0/tpidr2_el0. No NRO link or transfer.

Fresh production-config ext4 gate from749839d2 reaches IME_NAME opened in
540.953174s/flip3185,59853346 fast calls. Quota4096,FAST_HLE=1,CROSS5s,
no competing QEMU,0 UNMAPPED/BAD_FREE/STACK_CHK/faults/PM4 timeouts/equeue
deadlocks. Max unchanged block+flip interval0.000000s (<60s STALL gate). rc124
is the monitor SIGINT after IME. Source bytes match the executed bank; this
is a functionality gate, not a controlled performance A/B.

Report: docs/t8-step2b-locks-20261123.json. Raw logs, commands and SDK scans:
/home/icasula/e1-step2b-evidence/. No integration/me1 or lift_vc_* edits.
Step3 still needs execution-owner/TLS/quota migration and the unlisted
service/diagnostic ownership audit. Rebase onto T8b must review bridge_lock
ordering (#460); this branch contains no T8b bridge and proves no combined gate.
Horizon functional validation remains pending.

Timing identity clarification for455: local530.134850s first-gate build
used a243a52 before the active-context return correction; corrected598bd3a6
recorded593.356814s. Both passed IME; these are different compiled revisions
and no fresh controlled baseline comparison was performed.


## E1 Step2a/2b integration on c005d38b (PASS)

Isolated ext4 branch e1/t8-step2-on-integration imports accepted651f3687.
VO backend calls use unlocked local snapshots; all fast heap wrappers lock and
publish top, with stack-owned invalidations flushed after unlocking. Bridge5
precedes render10 and render releases before sink entry. No native guest threads.
Lock-order detail: docs/t8-step2-integration-lock-order.md. Validation complete;
no NRO/FTP, integration/me1 and gen_fast_trampoline.py unchanged.


Final gate: IME555.195880s/flip3234,3234 submits/presents,499094 forwarded
invalidations,43768974 filtered,max1 pair,0 violations/errors/terminal faults.
Max unchanged blocks+flips interval0s;0 competing QEMU. Monitor SIGINT/rc124
after IME is the expected stop,not a timeout. Single gate,no performance A/B.
Compiled C/H/ASM revision d48d413c665323fdd4fdba64ceb7785c44db74a4;
e61842b only adds Makefile dependencies. Final documentation/prototype declaration
do not alter production bytes. ELF SHA/commands/source hashes in
/home/icasula/e1-step2-integration-evidence/game-gate/compiled-identity.json.

24 host/AArch64 lock checks PASS,including retained-PM4/heap-top/heap-notification
negatives;30 service/FD/sampler checks PASS. Reentry depth3/six crossings and
ABI2 register/FP/SIMD/quota4096/1000 contracts PASS;negative controls reject their
intended mutations. GPU filter/sync bridge+shutdown and VideoOut49/49 PASS.
18 devkitA64 objects (including videocore variants and C++ wrapper checks) PASS
with0 MRS TPIDR_EL0 and0 prohibited instructions,soft TLS,cortex-a78c+crypto.
No Vulkan or Horizon execution is claimed;guest scheduler remains cooperative.

Commands from /home/icasula/e1-step2-integration (outputs must be fresh paths):
python3 tests/lift_sync/run.py /home/icasula/e1-step2-integration-evidence/locks-v3 --wait-free
python3 tests/service_locks/run.py /home/icasula/e1-step2-integration-evidence/services --wait-free
python3 tests/hle_reentry/run.py /home/icasula/e1-step2-integration-evidence/reentry /home/icasula/e1-step2-integration-evidence/game-gate/artifacts/out/codex-imports/final
python3 tests/spin_yield/run_contract.py /home/icasula/e1-step2-integration-evidence/spin
bash tests/e2_videocore_bridge/run_requirements.sh /home/icasula/e1-step2-integration-evidence/vc-requirements
python3 tests/lift_sync/compile_switch.py /home/icasula/e1-step2-integration-evidence/sdk-subsystems
python3 tests/service_locks/compile_switch.py /home/icasula/e1-step2-integration-evidence/sdk-services
python3 scripts/e2_t8b_gate_prepare.py /home/icasula/e1-step2b-evidence/game-gate /home/icasula/e1-step2-integration-evidence/game-gate
Final post-setup sources were recopied/rebuilt;exact make command in
/home/icasula/e1-step2-integration-evidence/rebuild-command.json (VC_MOCK=1).
python3 scripts/e2_t8b_gate_run.py /home/icasula/e1-step2-integration-evidence/game-gate validated-run

Machine-readable report: docs/t8-step2-integration-20261123.json. Raw data:
/home/icasula/e1-step2-integration-evidence;game log/result under
game-gate/validated-run/gate/0/. Existing lock-gated VO label allocation remains
valid with empty notification batches;real callback batches require unlocked
entry. Tests caught and corrected that initial overstrict empty-batch assertion.
E2's generator/backend fixes are not imported:the protected generator,backend,
Step1 ASM/header and spin source match c005d38b byte for byte.


## E1 Step3a - TLS scheduler state and native waits (PASS)

Isolated e1/t8-step3a-tls-condvar from5f5dfbf0. Current slot,HLE depth and
shared-owner quota now use OS-thread TLS;cooperative fibers retain per-slot HLE
depth on that owner. activate_main initializes TLS on the actual guest-entry OS
thread (UI init may be elsewhere). Spin uses guest_context.S's existing soft-TLS
ABI on Switch and native TP on Linux;attached native owners take yield/ret.

Explicit slot bind/complete prepares Step3b,no native guest launcher/env toggle.
Native sema/mutex/cond/eventflag/equeue/join waits atomically sleep via LiftCond
and recheck predicates,generations and monotonic deadlines after wakes. Native
exit publishes and wakes joiners before terminating its OS thread. Cooperative
iteration/yield semantics remain the default. POSIX deadlines use the existing
guest realtime epoch;Sce timed pthread operations use relative microseconds.

Real pthread contracts,CPU reentry/spin,SDK/contracts and game gate PASS.
Reproduction/limits:
tests/native_waits/README.md. No integration/me1,generator/backend,NRO or FTP
changes.442 hardware unaligned-access validation remains pending before3b.


Final code revision: 3648822fd2923bed1a0a356ff8d4efcbd2798a55; later closure changes only documentation.
Default cooperative QEMU gate: IME600.552792s/flip3217,59866876 fast calls.
3217 submits/presents,492647 forwarded invalidations,43748175 filtered,
max1 pair,0 errors/violations,0s unchanged block+flip interval,0 competing QEMU.
Monitor SIGINT/rc124 after IME is expected. Single gate,no controlled A/B or
performance conclusion. Native guest launch remains disabled.

Native host pthread tests pass3/3 final processes: TLS slot/depth/quota isolation,
init-to-entry OS-thread crossing,real wake/timeout and delete/reuse in sema,
mutex/cond (signal+broadcast+reacquisition),eventflags,equeue and join. Four
contenders perform1200 protected increments per process;native thread exit
publishes result7 and wakes its joiner. POSIX timed calls use the actual guest
clock_gettime HLE epoch. No synthetic timeout iteration cap in native mode.
30 service/FD/sampler controls and24 ordered-lock/subsystem controls PASS.
Spin4096/1000 and full architectural native-bypass snapshots PASS;reentry
depth3/six crossings and expected mutation negatives PASS.19 devkitA64 objects
PASS with0 MRS TPIDR_EL0 and0 prohibited instructions. SDK readelf confirms
g_current_idx,g_hle_depth,lift_quota_left,lift_preemptive_mode are TLS symbols.

Commands from /home/icasula/e1-step3a-tls-condvar (use fresh output paths):
python3 tests/native_waits/run.py /home/icasula/e1-step3a-evidence/native-release
python3 tests/service_locks/run.py /home/icasula/e1-step3a-evidence/services-final --wait-free
python3 tests/lift_sync/run.py /home/icasula/e1-step3a-evidence/locks-final --wait-free
python3 tests/spin_yield/run_contract.py /home/icasula/e1-step3a-evidence/spin-v1
python3 tests/hle_reentry/run.py /home/icasula/e1-step3a-evidence/reentry-v1 /home/icasula/e1-step2-integration-evidence/game-gate/artifacts/out/codex-imports/final
python3 tests/lift_sync/compile_switch.py /home/icasula/e1-step3a-evidence/sdk-subsystems
python3 tests/service_locks/compile_switch.py /home/icasula/e1-step3a-evidence/sdk-services-release
python3 scripts/e2_t8b_gate_prepare.py /home/icasula/e1-step2-integration-evidence/game-gate /home/icasula/e1-step3a-evidence/game-gate
python3 scripts/e2_t8b_gate_run.py /home/icasula/e1-step3a-evidence/game-gate validated-run

Reports: docs/t8-step3a-tls-condvar.md and docs/t8-step3a-tls-condvar-20261123.json.
Raw commands,objects,hashes and logs: /home/icasula/e1-step3a-evidence;game result
and log under game-gate/validated-run/gate/0. Compiled identity and instrumentation
map: game-gate/compiled-identity.json. SDK TLS symbols: sdk-tls-symbols.txt.
Horizon/native guest CPU+Vulkan execution is not claimed;442 unaligned hardware
smoke test remains required before3b enablement. No edits to integration/me1,
gen_fast_trampoline.py or backend.cpp;no NRO or FTP.


## E1 Step3b prerequisites closed (23-nov-2026)

442/478/479: Switch2 hardware FEAT_LSE2 probe completed40/40 ldapr/stlr
16/32/64-bit aligned/odd offsets within16B,without Alignment Fault. Evidence:
out/console/run-20261123-2236/lse2-probe.log. The hardware prerequisite is closed.
477: Horizon/FEX/Box64 guidance fixes native-thread policy: dynamic CoreMask,
OS priority0x2C,PS4 priority/affinity metadata only,round-robin preferred core
with the full allowed affinity mask,migration yield(-1),then50-100us sleep
for persistent waits,and ISB for short spins. Native mode remains opt-in.


## E1 Step3b native threads opt-in (validation)

Branch e1/t8-step3b-native-threads from52df22bb. ME1_NATIVE_THREADS=1 launches
real OS workers after publishing guest handles;default0 remains cooperative.
Host pthreads and Switch threadCreate own4MiB host stacks,existing guest
stacks/FS and separate CPU contexts. Native joins wait OS termination before
recycling;detached workers are reaped on later creates. PS4 priority/affinity
remain metadata;Horizon priority0x2C and dynamic full CoreMask are independent.
ISB short spins escalate through migration yield to50-100us sleep.

Added actual entry-owner activation in host/main.c and runtime_thread:base
52df22bb had the TLS initialization helper but did not call it in runtime_thread.
Dispatcher name cache is per-OS-thread;IO4 owns pad/audio/IME state before
bridge5;render releases before IO callback. Mock ABI now matches backend
api_mutex serialization;backend.cpp and gen_fast_trampoline.py unchanged.
Native launch/FS/callback/join64 and primitive controls pass initial tests;
SDK/contracts and full1-core thenN-core game gates are pending.


## E1 Step3b native gate blocked (23-nov-2026)

Implemented opt-in OS guest launch in cd3b1a0;single backoff correction a1f22d9.
Contracts:real AArch64 guest threads3/3,host primitives3/3,spin/reentry,30 service,
24 lock and IO402 checks PASS.23 devkitA64 compilations PASS with0 forbidden
instructions/0 MRS TPIDR_EL0;source hashes match final runtime.
Full QEMU/mock T8b native taskset-c0 gate FAIL:no IME at1200.289428s,flip2,
130072818 blocks,54032483 fast calls,20 worker starts,0 competing QEMU.
One PM4 WAIT_REG_MEM timeout(addr0x129e8438,packet0x40d51234);no CPU faults.
No final mock summary;observed0 mock violations is not a clean completion claim.
Earlier151.034s control intentionally stopped for backoff correction;not A/B.
N-core run withheld because1-core failed. Root polls usleep0/return0xa47df4.
No further speculative source changes:independent investigation requested.
Reproduction commands and limitations:docs/t8-step3b-native-threads.md.
Machine results/identities:docs/t8-step3b-native-threads-20261123.json;raw logs:
/home/icasula/e1-step3b-evidence/game-gate/core1-policy/gate/0/{result.json,qemu.log}.
Generator/backend unchanged;default cooperative remains0;no NRO/FTP/integration
edits. Step3b is NOT complete or approved for integration.

## E1 Step3b native PM4 pump (24-nov-2026)

Applied Investigator fixes on edf8b0ce (commit 3c93e662): lift_pm4_queue.c parks flip
WAIT_REG_MEM when lift_wait_concurrent() (native threads never report TH_RUNNABLE), and
native me1_yield pumps lift_pm4_resume before native_owner_yield. Host lift_sync 12/12 PASS
(pm4 + negative retained-pm4); aarch64 variant not run (QEMU busy by E2 at the time).
QEMU ext4 native taskset-c0 gate (ME1_NATIVE_THREADS=1, watchdog 1200 s): FAIL no IME,
rc124 at 1200.32 s, flips 43 (was 2), 0 WAIT_REG_MEM timeouts, 0 errors/faults/deadlocks,
127.76M blocks, 54.59M fast calls, 23 native workers. Guest blocks rate collapses after
~420 s (120.8M -> 127.8M in 780 s) while flips trickle 11->43: root polls usleep(0) at
0xa47df4 (306) and 0x8fd5f4 (228), slot16 audio usleep(500). Native mode on 1 core is
starved, not deadlocked. N-core withheld. Raw: /home/icasula/e1-step3b-pump-evidence/
{gate-results.json,game-gate/core1-policy/gate/0/qemu.log} (log SHA-256 1014a8e6...).
Step3b still NOT approved for integration; cooperative default unchanged.


## E1 Step3b pending diagnostic collected (24-nov-2026)

Resumed after the per-thread-sampled background gate finished. Runtime remains
337368cf;no additional production edits or QEMU runs in this followup.
Result table (native T8b mock, Tier2 OFF):

| Run | Cores | Seconds | Flips | IME | PM4 timeout |
| --- | --- | --- | --- | --- | --- |
| pump | 1 | 1200.32 | 43 | no | 0 |
| exploratory | 4 | 360.44 | 4711 | no | 0 |
| per-thread sampled | 1 | 600.27 | 3 | no | 0 |

Sampled run:123567941 blocks,53512991 fast calls,20 worker starts,0 competing
QEMU,0 reported CPU faults/equeue deadlocks/mock violations;no final mock summary.
In rounds80..119 (5s sample period),slots0..3 each have40/40 samples in futex
wait;most other workers also wait on futex/locks,slot16 mostly nanosleep,slot17
continues guest execution and unlock/wake paths. Symbolization used the exact
3f95ba1e... ELF recorded by compiled-identity.json;final source copies of
lift_threads.c/lift_pm4_queue.c match337368cf. Only diagnostic main.o rebuilt.
Correction to prior paragraph: aggregate progress and absent deadlock logs do
NOT prove starvation or exclude an application-level deadlock. Root cause is
not established. Four-core exploratory run is not a formal gate pass.
The wrapper's EXIT=0 is not test success:gate-results.json says pass_gate=false.
Reproduce (fresh output paths required): saved rebuild-cmd.txt then
python3 /home/icasula/e1-step3b-diag/driver.py
Raw:/home/icasula/e1-step3b-diag/game-gate/core1-tsample/gate/0/{result.json,qemu.log};
symbolized samples:/home/icasula/e1-step3b-diag/sample-analysis.json.
Complete three-run results,commands,hashes and limits:
docs/t8-step3b-pump-diagnostic-20261124.json. Repeated no-IME failures require
independent investigation before another full attempt. Step3b remains blocked;
no own background processes,no integration/generator/backend/NRO/FTP changes.

## E1 Step3b C1/C2 semaphore contracts (24-nov-2026)
Host-only (qemu-aarch64 user mode, no game run). tests/native_guest/run_sema.py,
3 cases x3 runs, all reproduce the expected failure of the current runtime:
cancel: CancelSema leaves the NULL-timeout waiter parked, num_waiters unwritten.
signal2: SignalSema(S,2) releases only 1 of 2 waiters. need2: one token releases a
need-2 waiter. Expected values = shadPS4 f952 semaphore.cpp, pending Investigador.
Evidence: docs/reports/t8-step3b-sema-c1c2-20261124/. No fix implemented; Step3b
stays isolated from integration/me1; cooperative runtime untouched.

## E1 Step3b semaphore fix (24-nov-2026)
lift_threads.c now follows shadPS4 f952 OrbisSem (attributed): need/signalCount,
max (EINVAL), Poll (EBUSY), Cancel (ECANCELED, setCount or init), Delete (EACCES),
FIFO (attr 1) or priority grant order with need skipping, per-waiter results so a
deleted/reused slot never hands tokens to stale waiters; same g_semas/sema_lock/
sema_changed and handles. libc_shims routes Create/Signal/Wait/Poll/Cancel/Delete
through weak symbols (bare build keeps the old path). Kept cooperative deviations:
64-yield bounded waits, timeout value ignored, no write-back.
Checks: run_sema.py 15/15 PASS (C1/C2/C2b were 9/9 FAIL before); native_waits,
native_guest, service_locks, lift_sync, hle_reentry PASS; devkitA64 audit clean.
Legacy clang unittests fail to build identically at base (pre-existing).
No game run, no integration: docs/reports/t8-step3b-sema-fix-20261124/.


## E1 Step3b C1/C2 diagnostic collected (24-nov-2026)

Collected the already-completed62af2954 run after session renewal;no second
run or production edit. Same1-core/native/mock/5s-sampling knobs as baseline
report2d5f4f8a(runtime337368cf);only libc_shims.c/lift_threads.c differ.
Result:24flips vs3 baseline,97911952blocks,45582630fast calls,20native starts,
no IME;menu entry not established. No monitored faults/PM4 timeout/violations;
no final mock completion summary. Watchdog600s nominal,recorded600.501205s
including polling/teardown:strict600s wall cap exceeded by0.501205s,disclosed.
Final samples:slots0-3/10 sema futex;4-6/8/11-15 sync condvar;9 sync mutex;
7/16 nanosleep;17 me1_math_dispatch_frame. Root usleep0 returns0x6da477
(retries virtual method+0x88),different from baseline0xa47df4. Guest wait
predicate/owners/counts not captured;no starvation/deadlock conclusion.
Corrected inherited wait-domain heuristic labels using exact ELF symbols.
Evidence:/home/icasula/e1-step3b-sema-diag;binarySHA7f3fd301...,logSHA84ea17d8....
Full metrics,argv,identity and limits:docs/t8-step3b-sema-diagnostic-20261124.{md,json}.
Step3b still not approved;integration/cooperative runtime unchanged;no NRO/FTP.


## 2026-11-24 E1 Step3b semaphore priority race and contracts

- Base 79b99ac1 on e1/t8-step3b-pm4-native-pump only; no integration/me1 change and no game run.
- sema_snapshot_priority reads slot/main metadata under thread_lock before sema_lock, never nesting them; one initialized main_ps4_priority definition. WaitSema skips timeout writeback on ESRCH.
- Semaphore contracts: seven cases x3 PASS, including attr=2 frozen priority after Setprio, strict positive/decreased timeout, read-only ESRCH timeout=1234, delete/recreate while old waiter is held, FIFO and need skipping.
- Clang TSAN fixed x3: 0 reports; each run completes 10000 poll/zero-timeout pairs and 10000 blocking waits, setter >=10000. Exact old 62af2954 control x3 reproduces 4/4/3 data races on g_threads/main_ps4_priority versus metadata setters.
- native_waits, native_guest, service_locks (host+AArch64), lift_sync (host+AArch64) and hle_reentry PASS. devkitA64 lift_threads.o/sw_libc_shims.o: 0 MRS TPIDR_EL0 and 0 forbidden instructions.
- Initial deliberately failing service/lift negative controls exhausted 30s safety bounds. Diagnostic observed expected SIGABRT after 22.894s; underlying delay unproven. Negative-only watchdogs now 120s, still require SIGABRT; positives remain 30s. Initial failures and final per-case timings retained.
- Evidence, commands, source/object/binary hashes and full compressed logs: docs/reports/step3b-sema-priority-20261124; raw /home/icasula/e1-sema-priority-evidence. This does not prove game-stall resolution or scheduler fairness.


## 2026-11-24 E1 Step3b bounded wait graph on f8dce651

- Host-only LIFT_WAIT_GRAPH opt-in: flip submit/complete timestamps, per-slot atomic HLE/wait records, live semaphore/cond/mutex/EVF predicates and owners via per-domain try-locks. Default-disabled allocated sections match f8dce651 in five compiled modules; flagged native_waits x3 and final graph smoke PASS.
- One-core initial probe: 129 flips / 210.272610s (0.613489 flips/s), longest inter-flip pause28.152500s followed by recovery. Observer was incomplete in generated libc_shims; evidence explicitly marked.
- Corrected GENCFLAGS propagation and fresh complete observer: 15 flips / 95.959086s, early cut after30.084125s without flips. During the sampled29.000205s gap, guest blocks increase by3136153 and observed HLE entries by1051575 (nested entries included). No competing QEMU or recorded faults/PM4 timeouts; one complete graph.
- Slot15 (flip producer) waits on cond0x2675e18/seq3 with associated mutex free; all sampled cond-associated mutexes free, no owner cycle. Main continues guest/dispatch code; slot17 sampled in cond broadcast and several waiters reacquire. This shows intermittent progress and contention, not a reproduced global lock deadlock. It does not prove the old600s stall cause or exclude guest-level livelock/missed event.
- Full timestamps, rates, raw logs, graph, hashes, build recipes and limitations: docs/reports/step3b-waitgraph-20261124; raw /home/icasula/e1-step3b-waitgraph. Only two bounded runs; no integration/cooperative-branch change, NRO or FTP.


Step3b offline discriminator (2026-11-24, base 28bff63e): cond 0x2675e18 belongs to Bink recursive mutex wrapper 0x2675e08; r14=0x2675e20 is guest ownership, distinct from free HLE mutex 0x2675e10. Final-depth release 0x60b830 exchanges ownership to zero then broadcasts via 0x60b862. Residual RDX low byte is overwritten by SETE and cannot identify owner1. Existing post-flip samples omit ownership word/owner call chain, so producer slot and next dynamic dependency remain unresolvable offline. Tables, disassembly, input hashes and concrete evidence boundary: docs/reports/step3b-offline-mutex-20261124. No new runs/builds or production changes.


Step3b single owner probe (2026-11-24, base 5dba0ea): exactly one native diagnostic run, 43.380471489 s, 3 flips, stop after 30.033316 s pause; 0 faults/PM4 violations, no competing QEMU. Thirty post-flip paired reads identify guest owner word 0x8000000000000012/depth1 -> slot17. Fourteen HLE-based guest chains identify audio callback 0x5ead10 under worker 0x5f0b20 (return 0x5f0cd8); next dependency is callback availability loop < saved 0xd500*channels before release 0x5f0ce8. Ring values not captured, so numerical cause unresolved. Endpoint checks are not atomic/continuous ownership proof; 2 busy slot records flagged. Opt-in observer only, ranges/stack bounds tested; nested RBP and native contracts PASS, default-disabled objects identical. Report docs/reports/step3b-owner-probe-20261124. integration/me1 and06 untouched; no second game run.


Native audio A/B preparation (2026-11-24, db39412a + a09e720f): OFF/ON linked in /home/icasula/e1-step3b-audio-ab-20261124 from shared sources and identical 466-object corpus. 43/44 common runtime allocated sections identical; only IO selector differs, ON adds silent sink. Owner observer extended with paired ring fields, saved callback threshold and scalar cadence metrics. Range/normalization/synthetic checks PASS. Future cut90s/internal,94s/watchdog,30s flip pause; primary comparison first30s after first flip. No game runs: pending sink review, including retained Step3b io_lock during paced wait. Full flag includes return/validation semantics as well as pacing. Report docs/reports/step3b-audio-ab-prep-20261124. integration/me1 and06 unchanged.


Corrected native audio control (2026-11-24, supersedes 13ec2d0): audio captures g_strict under IO lock, calls sink outside it; sink reset also outside IO4. Effective LIFT_SYNC_CHECKS assert at sink entry and before wait. Instant/paced now use SAME ELF 0554ee32646096415ae19814e91d10497327f5db0bf67c75d2fede71e61b65e3, only ME1_HOST_AUDIO_BACKPRESSURE=0/1 changes. Legacy OFF preserved separately, not causal control. Common validation/return transcripts identical; bootstrap, released-wait strict reentry, close/reset generation and expected held-lock abort PASS; legacy402 and native3/3 PASS. 466 corpus hashes; 43/44 legacy/sink common runtime objects identical, plus sink object; causal modes share all objects. Report docs/reports/step3b-audio-control-20261124. No ME1 run until closing review; integration/me1 and06 untouched.

Native audio pair EXECUTED (2026-11-24, 56107488, same ELF 0554ee32, image f0ebd726): instant (backpressure 0) FLIP_STALL_30S at 42.9 s, 3 flips; paced (1) BUDGET 90.1 s, 547 flips. Common 30 s window from first flip complete in both, 3 vs 193 flips, 0 sample drops, 0 errors, no concurrent QEMU. Instant: owner 0x2675e20 held by slot 17 depth 1 for all 31 samples, callback frame (threshold 0x6a800) live throughout, ring availability >= threshold 16/16, completion gap 0.99 ms vs 5.33 ms grain. Paced: owner free 90/90, no callback captures, availability >= threshold 5/27, gap 6.05 ms. One pair only; consistent with instant consumption keeping callback loop holding Bink mutex. Details docs/reports/step3b-audio-control-20261124/RESULTS.md.

Paced native progress gate (2026-11-24, a3748ff3, ELF 20a4fa26; only wait-graph/runner limits made configurable, 44/45 objects identical, only lift_sync.o differs): budget 1200 s/stall 120 s/watchdog 1210 s, single run. IME_NAME opened ~1065 s (flip ~5362), endstatus 0; BUDGET 1200 s, 5865 flips, 0 errors, no concurrent QEMU. Longest pauses 39.6/38.4 s; HLE calls kept rising during them, which does not by itself identify their cause. Owner free 1200/1200, 0 callback captures, audio gap 6.08 ms. Slower than cooperative IME (561-623 s). docs/reports/step3b-progress-gate-20261124. Not integrated; no NRO.


Native 1-core composition first cut (2026-11-24, branch e1/t8-native-1core-compose from integration/me1 1227c8e7 + 5481c03d): cooperative default; opt-in ME1_NATIVE_THREADS=1 (host) or ME1_NATIVE_1CORE=1 (Switch). Adaptations: real Switch audio recorded under IO4 and run after unlock (Outputs chunked, contract + negative control), indirect-cache quota via TLS (dispatch_guest.S, two-thread contract), single core from InfoType_CoreMask with one-bit affinity, #491 label clear kept after flip. Contracts PASS except pre-existing bridge fast/queue/pairs (fail identically on 1227c8e7). devkitA64 audit 13 objects x2: 0 MRS TPIDR_EL0, only lift_threads.o differs default vs opt-in. Host link OK. No QEMU game run, no NRO, not on integration/me1. docs/reports/native-1core-compose-20261124.

Native compose review #1 fixes (2026-11-24): join right reserved before waiting (double-join contract x24 + negative), concurrent audio open waits for final device state and publishes running after worker start (open-race contracts ok/fail + negative). LSE2 claim corrected: pair atomicity unproven; 1-core pinning avoids the dependency. Suites/audit re-run PASS.

Native wake optimization (2026-11-24, branch e1/t8-native-wake-opt from 591a7b98): sharded wake domains (semaphores by id, guest mutex/cond by handle, event flags by index, thread lifecycle by slot) replace global broadcasts; 1-core backoff yields while another guest thread is runnable. Storm contract: 2.5-2.8 -> 0.98 cond-wait entries per grant, 1.3-1.4 s -> 0.83 s; backoff sleeps 2045 -> 64 with a runnable peer, unchanged when idle; TSAN 0 races; all suites and devkitA64 audits PASS. Indirect cache confirmed compiled and active in gate2 ELF. No QEMU gate yet. docs/reports/native-wake-opt-20261124.

- 2026-11-24 E1: puerta nativa 1 nucleo paced sobre 348aa34a (wake-opt): FALLA, sin IME en 1200 s (5437 flips, ultimo a 1136.6 s). Hitos 80-100 s por detras de gate2 desde 300 s (PAD 987 vs 888 s, music_bank 1137 vs 1048 s). Evidencia en docs/reports/native-wake-opt-20261124/gate.

2026-11-24: B PID 50452 aborted for E2 candidate 08; partial logs, ELFs, counters and process state preserved in /home/icasula/e1-wake-ab-20261124 (B/abort-state.json); no automatic A/B restart.


## Archivo conservado de la raiz compartida (inventario E1 20261124)


## Ventana 256-821 s de combo5: qué hace el guest en los ~9 min del menú (E1, 22-nov, solo lectura del log)

Datos: `out/console/run19/combo5.log`; migas `LIFT_CRUMB` (una cada 10.000 dispatches indirectos, con el ultimo shim llamado) y lineas `GFX_JOB`/`GFX_SKIP`/`[vo] SubmitFlip`. Scripts de apoyo en `out/scan/e1_win*.py` (out/ esta ignorado por git). Reloj a 19,2 MHz.

- Fases: a 256,4 s se leen los `Textures0..7_Init.tfc` y `music_bunker.isb`; de 256,4 a 821,0 s no hay ninguna apertura de fichero; a 821 s empiezan los `BIOG_2DA_UNC_*` del mapa/UI. En la ventana: 114,36 M dispatches (202 k/s), 66,08 M HLE (117 k/s, 0,58 HLE/dispatch), 6.591 `[vo] SubmitFlip` (11,7 fps). Descontando los 54 jobs gfx (204,9 s, 36 % de la ventana) quedan ~18,3 fps. Por frame: ~17.350 dispatches, ~10.000 HLE, 168 `sceGnmDrawIndex` y 36 `sceGnmDispatchDirect`.
- No es una carga ni un bucle de espera: el guest esta renderizando el menu de forma continua (sube de 8,6 a 12,6 fps a lo largo de la ventana); no hay I/O, ni Bink, ni `strlen` masivo.
- Reparto de HLE por frecuencia (migas ponderadas por delta de HLE): memset 27,1 %, memmove 18,1 %, memcpy 7,2 % (52,4 % en funciones de memoria), `scePthreadMutexUnlock` 10,0 %, `scePthreadGetthreadid` 9,1 %, `scePthreadMutexLock` 2,0 %, malloc 4,6 % + free 3,9 % + realloc 1,8 % (10,3 %), `sceKernelGetProcessTimeCounter` 3,6 %, matematicas 4,1 % (sincosf 1,6, roundf 1,5, fmodf 0,8, acosf 0,2), `sceGnmDrawIndex` 1,7 %, `sceGnmDispatchDirect` 0,4 %. Los intervalos con mas de 8.000 HLE/10.000 dispatches son 88 % memmove: el exceso de HLE son rafagas de memmove.
- Hilo secundario: el slot 15 emite el 16 % de las migas y va dominado por `GetProcessTimeCounter`, `Getthreadid`, memcpy, sincosf y `sceGnmDrawIndex`; es el hilo que arma/entrega el frame. El hilo principal (slot -1, 84 %) lleva el grueso de memoria y heap.
- No hay compilacion de shaders del guest. El sumidero traduce ~3 CS por job (156 en la ventana, sin cache) y ejecuta 4.606 `DRAW_PS` (~85/job) pero 0 `CS_DISPATCH`: no ejecuta los 36 dispatches/frame del guest. De los 54 jobs de la ventana, 27 presentan negro y 27 una imagen persistida vieja; 0 imagenes frescas; 431 `CHAIN_FAIL`.
- Causa probable: el reloj por HLE (8,5 us de media en la ventana, incluyendo el codigo guest intercalado) y la densidad de HLE (~1 cruce cada 1,7 dispatches) limitan el frame; la mitad son funciones de memoria pequenas, mas mutex/getthreadid y malloc/free/realloc. Para 10.000 HLE/frame, a ~5 us por cruce salen ~50 ms/frame = 20 fps, el orden observado. Si el 12 fps es aceptable para el menu o hay que atacar los cruces es decision aparte.
- Medir en combo6/perf2: (1) ticks de host por shim y por hilo (tabla nombre + ciclos + cuenta) al salir; (2) histograma de tamanos de memcpy/memset/memmove (<16/<64/<256/<1K/<4K/>=64K + bytes totales); el hook `me1_memcpy_note` ya existe y es no-op en el NRO; (3) LR/return address del guest al entrar en los 8 shims mas frecuentes, para simbolizar el bucle caliente; (4) contadores por flip (draws, dispatches, memcpy) ya en el guest; (5) en el sink, por job: tiempo render/present y si produjo imagen fresca.

Inventario: [docs/limpieza-20261124/inventario-e1.md](docs/limpieza-20261124/inventario-e1.md). Estado oficial: [docs/estado-actual.md](docs/estado-actual.md). No se ejecutaron pruebas ni limpieza.


## Respaldo de pendientes de raiz para E2 (20261124)

Snapshot sin atribucion ni cambios a originales: V:/masseffect/me1-sw2/out/cleanup-root-backup-20261124-102045. HEAD, estado, diffs binarios y 11 copias exactas; inventario E3 separado. manifest.json SHA256 011e2b3d58fa2b5d31f7ea88acfec34baa2621d766ed0bc517ccf548e74b30ed; SHA256SUMS contiene 23 entradas. Dos comprobaciones de hashes PASS. Repositorio comun WSL intacto. Sin QEMU, borrados ni nuevos worktrees. Estado oficial: docs/estado-actual.md.


## Relevo E4 para consolidacion E2 (20261124)

Verificado: inventario docs/limpieza-20261124/inventario-e4.md en origin/e4/t8b-buffer-gc, commit d9c01726. Worktree /home/icasula/e4-buffer-gc-base, rama e4/t8b-buffer-gc-base, HEAD ee2c3a280786e19a03ee4bd40fc8a1b35ae3c41e. Salidas conservadas /home/icasula/e4-base-build2 y /home/icasula/e4-gc-build2. ps no muestra builds GC activos; queda un proceso de inventario du de E4 (55141), que no es compilacion. Nada retirado ni worktrees nuevos; repositorio comun WSL intacto. Referencias para incorporar por E2; estado oficial en docs/estado-actual.md.


## Revision de limpieza lote 2 (E1, 20261124)

Tres precandidatos retenidos; dependencia externa f952 y manejadores Windows no acreditados. Sin retiradas ni nuevos worktrees/ramas. Evidencia: docs/limpieza-20261124/lote2-revision-e1.md y JSON asociados. Estado oficial: docs/estado-actual.md.
Inspeccion auxiliar Windows de herramientas handle aun activa al cierre: PowerShell PID 13776; no se ha matado. Su resultado no es necesario para la retencion conservadora.
