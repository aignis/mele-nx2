# P-D1 / P-D2 — funciones reales del juego ejecutadas y verificadas en ARM64

**Fecha:** 2026-11-17 · **Responsable:** DeepSeek · **Entorno:** clang 23.1.5 (`--target=aarch64-none-elf`) + QEMU 11.1 (`-M virt -cpu max`)
**Criterio del hito (coordinación):** función real traducida, entrada conocida, salida observable
verificable, **sin** `--unresolved-symbols=ignore-all` ni stubs vacíos.

## Montaje

1. `tools/extract_fn.py` corta **verbatim** la función del corpus emitido por el lifter (cabecera con
   fichero:línea de origen; el cuerpo no se toca).
2. `tools/macho_asm_to_elf.py` la pasa a sintaxis ELF.
3. Se enlazan sólo: `runtime/bare/test_isolated.c` + `runtime/bare/guest_bridge.S` + las dos funciones.
   **Cero símbolos sin resolver** (el enlace falla si falta algo: no hay red de seguridad).
4. `runtime/bare/guest_bridge.S` fija el convenio observado en el listado:
   `RAX=x19 RBX=x20 RCX=x21 RDX=x22 RSI=x23 RDI=x24 RBP=x25 RSP=x26`, `x27`=TLS, `x28`=base huésped.

## Resultado (salida real de QEMU)

```
me1-sw2 isolated-function tests
fn_0x423d0(0x1000): got 0x0000000000001008 want 0x0000000000001008  PASS
fn_0x423d0(0x20000): got 0x0000000000020008 want 0x0000000000020008  PASS
test2: calling fn_0x4934a0...
test2: returned
fn_0x4934a0 stored float: got 0x000000003fc00000 want 0x000000003fc00000  PASS
RESULT: PASS
```

| Prueba | Función (origen) | Qué prueba | Esperado | Obtenido |
|---|---|---|---|---|
| P-D1a | `_fn_0x423d0` (`code_004.s:33114`) — listado: `LEA RAX,[RDI+0x8]` | retorno en RAX (x19) y argumento en RDI (x24), dos entradas distintas | `0x1008` | `0x1008` ✓ |
| P-D1b | idem, entrada `0x20000` | independencia del valor | `0x20008` | `0x20008` ✓ |
| P-D2 | `_fn_0x4934a0` (`code_094.s:57234`) — listado: `VMOVSS [RDI+0x60], X0` | **escritura en memoria huésped** `[x28, x16]` y paso de float en S0 | `0x3FC00000` (1.5f) en `guest[RDI+96]` | igual ✓ |

## Hallazgo que esto destapó (y que afectará al runtime de la consola)

La primera ejecución de P-D2 moría con `Undefined Instruction` en `ELR=0x200`. Causa: **en bare-metal
arranca `CPACR_EL1.FPEN = 0`, es decir FP/SIMD atrapado**, y la función del juego usa `s0`. El vector de
excepción (0x200) entra en bucle. Arreglo: habilitar FP/SIMD antes de ejecutar código huésped:

```c
mrs x0, cpacr_el1 ; orr x0, x0, #(3 << 20) ; msr cpacr_el1, x0 ; isb
```

En la consola, libnx ya lo deja habilitado, pero cualquier runtime propio (o un arranque alternativo bajo
kaiHEN) tiene que hacerlo explícitamente. **Un solo `str s0` bastó para provocar el fallo**, así que este
«detalle» habría aparecido en el peor momento (primer frame con shaders) si no se prueba antes.

## Reproducir

```powershell
python me1-sw2\tools\extract_fn.py me1-sw2\out\lift 0x423d0  me1-sw2\runtime\bare\fn_423d0.s
python me1-sw2\tools\extract_fn.py me1-sw2\out\lift 0x4934a0 me1-sw2\runtime\bare\fn_4934a0.s
python me1-sw2\tools\macho_asm_to_elf.py me1-sw2\runtime\bare\fn_423d0.s  me1-sw2\out\iso\fn_423d0.s
python me1-sw2\tools\macho_asm_to_elf.py me1-sw2\runtime\bare\fn_4934a0.s me1-sw2\out\iso\fn_4934a0.s
clang --target=aarch64-none-elf -nostdlib -ffreestanding -O2 -fuse-ld=lld `
  -Wl,-Ttext=0x40000000 -Wl,-e,_start -o me1-sw2\out\iso\iso_test.elf `
  me1-sw2\runtime\bare\test_isolated.c me1-sw2\runtime\bare\guest_bridge.S `
  me1-sw2\out\iso\fn_423d0.s me1-sw2\out\iso\fn_4934a0.s
qemu-system-aarch64 -M virt -cpu max -m 256 -nographic -kernel me1-sw2\out\iso\iso_test.elf
```

## Qué queda para P-D3 (entrada real)

- Imagen huésped empaquetada **de Codex** (P-C1) cargada en `x28`, con relocaciones aplicadas y TLS.
- Sustituir los shims vacíos por los reales conforme se implementen; el primero con argumentos y retorno
  comprobados (candidatos ya conocidos: `sceKernelSetThreadAtexitCount`, `sceLibcMspaceCreate`,
  `__cxa_guard_acquire`, `Json2.Initializer::initialize`).
- Mantener el criterio: nada de `--unresolved-symbols=ignore-all` en la prueba que cuente como hito.
