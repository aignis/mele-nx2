# runtime/switch — probe de E/S (runtime-io)

NRO de diagnóstico para Switch 2 construido con libnx (devkitPro): monta la SD
(`fsdevMountSdmc`), lee `sdmc:/probe.ini` (`file=<ruta>`) o usa `sdmc:/switch/runtime-io.bin`
por defecto, y reutiliza `runtime/vfs` + `Me1GuestFiles` para leer los primeros 64 KiB.
Informa tamaño, bytes leídos, tiempo y los primeros 16 bytes en hexadecimal (por pantalla y
con flush por línea en `sdmc:/rtio.log`), muestra `pulsa + para salir` y tiene timeout de 60 s.
No toca `runtime/bare/`.

## Build (WSL Ubuntu)

    export DEVKITPRO=/opt/devkitpro
    cd runtime/switch && make clean && make    # -> dist/runtime-io.nro

El Makefile usa el toolchain Switch 2 de libounce (`switch2_rules`, sus `switch.specs`,
`-lkaihen -lnx`) y copia
el NRO a `dist/runtime-io.nro` (fuera del control de versiones; ver `.gitignore`).

## Mapa del port (runtime/bare)

Diagnóstico de compilación individual con el toolchain NRO en modo hosted (newlib +
cabeceras de libounce, `-D__SWITCH__ -D__SWITCH2__`, sin `-nostdlib` ni `-ffreestanding`,
solo `-c`, sin enlazar). Los tres ficheros **compilan**; los obstáculos reales son de
enlace y de plataforma, no de sintaxis.

| Fichero | Compila | (a) libc: chocan / faltan | (b) asm / plataforma | (c) linker script / `-Ttext` |
|---|---|---|---|---|
| `libc_shims.c` | limpio (0 err / 0 warn) | no redefine nombres libc (HLE por `hle_dispatch`) → sin choques; faltan al enlazar: `guest`, `toc_blob_start/end`, `filelist_start/end`, `me1_gnm_dispatch`, `me1_math_dispatch`, `recomp_lookup_guest`, `call_guest_cb`, `me1_log`, `me1_puts` | semihosting `hlt #0xf000` (`sh_call`, ops `SYS_OPEN/FLEN/SEEK/READ/CLOSE/GET_CMDLINE`); `mrs cntfrq_el0`/`cntvct_el0`; registros fijos x0/x1 | direcciones huésped fijas: HEAP `0x10000000`, DIRECT `0x40000000`, TLS `0x02FEF000`, LIBC_TABLES `0x0C000000`; `guest[]` externo (ventana 2 GB) que un NRO no provee |
| `runtime.c` | limpio (0 / 0) | faltan: `shim_table`, `shim_table_len`, `_fn_0x80`, `call_guest_entry` | UART MMIO fijo `0x09000000/0x09000018` (QEMU) | define `_start` y `guest[48 MB]` estático; espera `-e _start` y `-Ttext=0x40000000`; choca con el `_start`/crt0 de libounce |
| `threads.c` | 1 warn (`current_slot` estática sin usar) | faltan: `ctx_switch`, `call_guest_thread`, `recomp_lookup_guest`, `me1_log` | `msr daifset/daifclr, #2` (máscara IRQ de EL1; no disponible en userland Switch 2) | stacks huésped fijos `0x06000000 + i·0x100000`; depende de `threads.S`/`guest_bridge.S` y del guest base que inyecta `runtime.c` |

En el build bare esos símbolos los aportan las tablas generadas por `tools/gen_*.py`
(`shims_gen.c`, `imports_gen.c`, `dispatch_gen.c`, …), los `.S` (`toc_blob.S`,
`filelist_blob.S`, `guest_call.S`, `guest_bridge.S`, `threads.S`) y el corpus levantado.
Todo eso vive fuera de `runtime/switch/` y es el trabajo de port real.
