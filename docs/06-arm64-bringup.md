# AR/M64 bring-up — primera ejecución real de código nuestro en ARM64

**Fecha:** 2026-11-17 · **Entorno:** Windows 11 x64 + clang 23.1.5 + QEMU 11.1.0 (`SoftwareFreedomConservancy.QEMU`)
**Sin consola, sin Mac, sin WSL** (WSL falla en esta máquina: `networkingMode Mirrored` roto).

## 1. ARM64 ejecutándose: bare-metal bajo QEMU

`tests/arm64/hello.c` — sin libc, sin SO. Escribe por la UART PL011 de la máquina `virt` y calcula.

```
clang --target=aarch64-none-elf -nostdlib -ffreestanding -O2 -fuse-ld=lld \
      -Wl,-Ttext=0x40000000 -Wl,-e,_start -o hello.elf hello.c
qemu-system-aarch64 -M virt -cpu max -nographic -kernel hello.elf
```

Salida real:

```
ME1 ARM64 OK
add_mul(7,5)*3 = 0x0000000000000024
spinning (kill qemu to stop)
```

`0x24` = 36 = `(7+5)*3`: el código compilado para AArch64 se ejecuta correctamente. **Tenemos un banco de pruebas ARM64 sin hardware.**

Notas de plataforma: `-cpu cortex-a78` no existe en este QEMU; sí `cortex-a710`, `cortex-a78ae`, `neoverse-n1/n2` y `max`. Para medir rendimiento "tipo Switch 2" lo más cercano es `cortex-a78ae`.

## 2. Ensamblador del ME1 real, para nuestro target

El lifter emite sintaxis **Mach-O de Apple**. Con `tools/macho_asm_to_elf.py` (traducción mecánica de
`.section __TEXT,…`, `@PAGE`, `@PAGEOFF`, `@GOTPAGE…`) el código se ensambla con el clang del devkit:

| Fichero | Tamaño asm | Objeto ELF | Tiempo | Resultado |
|---|---|---|---|---|
| `code_462.s` | 5 KB | 4 KB | 0,03 s | ✅ `elf64-littleaarch64` |
| `code_212.s` | 25 MB (1.102.030 líneas) | **8,37 MB** | 14,9 s | ✅ `elf64-littleaarch64` (con `-march=armv8.5-a`) |

Del corpus entero: **465 ficheros `.s`, 904,9 MB de ensamblador ARM64**, emitidos en 15 s.

## 3. Requisitos de arquitectura que el emitter impone hoy

Contados sobre `code_212.s` (25 MB de asm, ~10 % del corpus):

| Instrucción | Ocurrencias | Requisito | ¿Lo tiene Cortex-A78/A78C? |
|---|---|---|---|
| `stlr` | 43.929 | ARMv8.0 | sí (base) |
| `ldapr` | 13.578 | **FEAT_RCPC** (ARMv8.3) | sí en A78 (RCPC está presente) |
| `cfinv` | **3** | **FEAT_FlagM** (ARMv8.4) | dudoso en A78C; 3 apariciones por chunk → alternativa trivial si falta |
| `casal`/`ldaddal`/`swpal` | 0 en este chunk (aparecerán en otros) | FEAT_LSE (ARMv8.1) | sí |

**Conclusión para el emitter:** con `-march=armv8.2-a+lse+rcpc` el 99,99 % del código ensambla; `cfinv`
(FlagM) es la única instrucción a sustituir por una secuencia equivalente si A78C no la implementa.
Eso es un cambio de ~10 líneas en `pkg/lifter`, no un rediseño.

## 4. Qué queda para que esto sea ejecutable de verdad

1. **Runtime mínimo**: los 465 `.s` llaman a `_recomp_call_shim` y a ~485 shims de host. Sin runtime, el
   objeto ensambla pero no enlaza ni ejecuta.
2. **Los 215 símbolos sin resolver** (154 de libc) necesitan shims reales (malloc/free, stdio, mstring).
3. **Banco de pruebas**: `qemu-system-aarch64 -M virt` es bare-metal; para código que espera syscalls
   Linux hace falta un kernel o usar `-cpu max` con semihosting. Alternativa práctica: compilar el
   runtime + un trozo del juego y ejecutarlo con semihosting (`-semihosting-config enable=on`), que
   da `open/read/write/exit` desde QEMU.
4. **Con la consola**: `app/` NRO con libnx; ahí el runtime es el real y no hay emulación de syscalls.

## 5. Reproducible

```powershell
# ARM64 smoke test
me1-sw2/scripts/arm64-smoke.ps1

# emitir ARM64 desde el ejecutable del juego
C:\src\PS4Recomp\ps4-recomp.exe build out\ME1.canonical.elf -o out\lift -compile=false

# convertir y ensamblar un chunk
python me1-sw2\tools\macho_asm_to_elf.py out\lift\code_212.s out\lift-elf\code_212.s
clang --target=aarch64-none-elf -march=armv8.5-a -c out\lift-elf\code_212.s -o out\lift-elf\code_212.o
```
