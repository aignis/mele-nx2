# Ejecutable ARM64 de ME1 — cómo se construye, qué ejecuta y dónde está el límite

**Responsable:** DeepSeek · **Fecha:** 2026-11-17 · **Artefacto:** `out/me1_arm64.elf` (310,9 MB)

## Qué es

Un ELF `aarch64-none-elf` que arranca en QEMU y ejecuta el **código traducido del juego**:

| Componente | Origen |
|---|---|
| Corpus ARM64 | 465 chunks de PS4Recomp (904,9 MB de asm) ensamblados para ELF |
| Imagen huésped | P-C1 de Codex (`out/codex-guest/verified`, 41.420.360 B) copiada a la base de `x28` |
| Parches de función | P-C2 (`me1_apply_function_imports`, 2.956 slots con identidad huésped) |
| JUMP_SLOT (697) | política propia: dirección del puente host |
| Objetos (4) | `tools/gen_objects.py` → celdas huésped de 64 B |
| Llamadas indirectas | `runtime/bare/dispatch_guest.S`: búsqueda binaria sobre 74.911 entradas |
| HLE | `runtime/bare/libc_shims.c` + `pd3_entry.c`: `str*`/`mem*`/`wcs*` sobre memoria huésped, bump allocator, guards de C++, pthread básico, guards de rango |

## Cómo se construye y se ejecuta

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build-runtime.ps1   # 4,4 s con caché
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run-runtime.ps1 -Seconds 30
```

`build-runtime.ps1` encadena: verificar P-C1/P-C2 → levantar con PS4Recomp (si falta) → convertir y
ensamblar 465 chunks (si falta) → generar tablas → enlazar. `-Force` rehace levantar/ensamblar.

## Qué se observa al ejecutarlo (traza real)

```
me1-sw2 P-D3: guest image 41420360 bytes, slots type7=697 type1=2960 (of 3657)
apply_function_imports rc=1
entering _fn_0x80 (rdi=args, rsi=argv)
[hle] _init_env (resolved by site) …
[hle] atexit … ×2
[hle] scePthreadMutexattrInit / Settype ×2 / MutexInit / MutexattrDestroy
[hle] strncpy …
[hle] __stack_chk_fail …
[ind] UNMAPPED rip=0x2ca35
[hle] __cxa_atexit rdi=0x248d0 …
```

Es decir: la entrada real del juego ejecuta su `crt`, crea mutex, copia cadenas, registra callbacks y
continúa **sin excepción de CPU** durante más de 30 s (CPU al 100 %, 528 MB, 2 hilos).

## Dónde está el límite ahora (evidencia, no hipótesis)

1. **Bucle de espera del propio juego.** La traza de PC muestra 489.228 de 493.409 muestras en el `ret` de
   `_recomp_indirect_call`: el juego hace millones de llamadas indirectas en un bucle cerrado. No es un
   bucle de nuestro runtime (comprobado desensamblando `0x40002828`).
2. **`__stack_chk_fail` se invoca**, lo que significa que el canario de pila no coincide: el objeto
   `__stack_chk_guard` (NID `f7uOxY9mM1U`) está en una celda huésped a cero y el código espera un valor
   inicializado por la libc del juego.
3. **`[ind] UNMAPPED rip=0x2ca35`**: destino calculado que no es inicio de función en el corpus (no existe
   `_fn_0x2ca35`), señal de un puntero mal construido aguas arriba.

## Siguiente paso técnico (en orden de valor)

1. **Inicializar `__stack_chk_guard`** con un valor no nulo consistente y comprobar si desaparece
   `__stack_chk_fail`; si desaparece, el bucle probablemente sea otra cosa.
2. **Modelo de hilos cooperativo** (fibras/ucontext como PS4Recomp): sin él, cualquier espera entre hilos
   del juego se convierte en un bucle cerrado. Es el bloqueo de fondo más probable.
3. **Triage de `0x2ca35`**: capturar el RIP huésped que lo produjo (instrumentar `_recomp_indirect_call`
   para loguear el llamador con una ventana de historial).

---

## Iteración posterior: instrumentos añadidos y qué descartaron

1. **Canario**: se leyó el valor global (`__stack_chk_guard`) y la copia de marco en el momento del
   `__stack_chk_fail`. Ambos son **0** (`guard=0x0`, `at_rdi=0x0`), así que la comparación pasaría: esa
   llamada **no** es un fallo de canario. Descartado como causa del bucle.
2. **Repuntado de objetos**: se probó a dejar los 4 slots de objeto con el valor de la imagen en vez de
   apuntarlos a celdas huésped (hipótesis: el slot *es* la variable). El comportamiento no cambió; se
   mantiene esta política porque respeta el layout del ELF.
3. **Muestreo de llamadas indirectas**: se instrumentó `recomp_lookup_guest` con contador y aviso cada
   1.024 llamadas. **Nunca dispara**, aunque la traza de PC muestra ~480.000 ejecuciones del `ret` de
   `_recomp_indirect_call` en 2 s. Conclusión: el PC caliente está mal atribuido por `-d exec` (QEMU
   reporta el bloque, no siempre la instrucción) o el bucle no pasa por nuestro wrapper. Instrumento
   descartado hasta tener un depurador real.

## Siguiente instrumento (definido, no adivinado)

QEMU expone gdbstub (`-s -S`), y tenemos **LLVM 23** instalado, así que `lldb` puede conectarse:

```powershell
qemu-system-aarch64 -M virt -cpu max -m 1024 -nographic -kernel out\me1_arm64.elf -s -S
lldb --one-line "gdb-remote 1234" --one-line "breakpoint set -n _recomp_indirect_call" ...
```

Con eso se obtiene el **PC huésped del llamador** del bucle (no el bloque difuso de `-d exec`), que es el
dato que falta para decidir entre: espera entre hilos (necesita fibras) o puntero mal construido
(`0x2ca35`).
---

## Iteración de depuración (resultados)

**gdbstub de QEMU + lldb 23: funciona.** Con `-s -S` y `gdb-remote 1234` se puede parar el ejecutable en
`_start` y poner breakpoints por símbolo. Primera captura útil:

```
breakpoint 1.1: _recomp_indirect_call
  x0  = 0x0000000000024af0     (destino huésped)
  x30 = 0x000000004032e61c  L_fn_0x20_loc_0x72 + 20   (llamador: _fn_0x20 + 0x72)
```

**`_fn_0x20` es el análogo de `__libc_init_array`**: recorre un array de inicializadores y los invoca por
puntero (`LEA RBX,[start]`, `CMP RBX,[end_ptr]`, bucle con llamada indirecta). Medido en la imagen:

| Dato | Valor |
|---|---|
| `start` (0x2645558) | `0x2645558` |
| `end_ptr` (contenido de 0x259aaf0) | `0x2645558` |

Es decir, **el array está vacío** (`end == start`): la inicialización estática no itera. Por tanto el bucle
no viene de ahí y descarta también la hipótesis del canario (ambos valores eran 0).

**Estado del instrumento**: la captura de una *secuencia* de llamadas indirectas requiere que lldb ejecute
un `continue` dentro de un `breakpoint command` (el fichero de comandos con BOM rompía el arranque; ya
corregido). Queda afinarlo, pero la vía está abierta y es la herramienta correcta para el siguiente paso.

## Resumen del estado del ejecutable

- `out/me1_arm64.elf` arranca, ejecuta el `crt`, crea mutex, copia cadenas, registra callbacks y **no sufre
  excepción de CPU** durante >30 s.
- Después entra en un bucle cerrado del propio juego. Descartadas con datos: fallo de canario, array de
  inicializadores, y llamadas indirectas sin tabla (ya implementadas).
- Candidato principal restante: **espera entre hilos** (el juego espera algo que solo otro hilo
  produciría) → modelo de fibras cooperativo, que es la siguiente pieza de arquitectura.
---

## P-D10 — bug del puente corregido (hallazgo de Codex) y vía rápida host

**Bug confirmado y corregido.** En `_recomp_indirect_call` se restauraba `x30` **antes** del `blr x0`.
`BLR` escribe en LR la dirección de la instrucción siguiente — que era `ret` — así que `ret` saltaba a sí
mismo: bucle infinito en una sola instrucción. Eso explica exactamente el `ret` caliente (480k muestras en
2 s) **sin nuevas entradas al lookup** (el contador de muestreo nunca llegaba a disparar).

Correcciones aplicadas en `runtime/bare/dispatch_guest.S`:

1. **LR conservado hasta después del target**: se guarda el LR del llamador en el marco, se hace `blr` del
   destino y **después** se restaura y se ejecuta `ret`. Para el *jump* se hace `br` (tail), que no toca LR.
2. **Estado huésped preservado alrededor del lookup C**: se salvan/restauran `x8-x15` (r8-r15 huésped) y
   `q0-q7` (xmm0-7), que el compilador del lookup puede destruir. Igual en `_recomp_dispatch_external`.
3. **Vía rápida para direcciones host**: los `JUMP_SLOT` llevan la dirección del puente host y el código las
   llama *indirectamente*. Si el destino no está en espacio huésped (≥ `0x40000000`) se ramifica directamente
   (`blr`/`br`), sin pasar por el lookup. Antes eso producía oleadas de `[ind] UNMAPPED rip=0x4000xxxx`.

**Validación (traza real tras el fix):**

```
[hle] _init_env …            gret=0x99
[hle] atexit … ×2            gret=0xa1, 0xad
[hle] scePthreadMutexattrInit/Settype/MutexInit/MutexattrDestroy  gret=0x2ca80..0x2cae5
[canary] guard=0x0 at_rdi=0x0 rdi=0x2fafe68
[hle] __stack_chk_fail       gret=0x2ca35
[ind] UNMAPPED rip=0x2ca35 → 0xb → 0x2fafeb0 → 0x90
[hle] scePthreadMutexDestroy …
```

Ya **no hay bucle en el `ret`**: la ejecución sigue tras `__cxa_atexit` y llega a más código (con destinos
inválidos, señal de que venimos de una ruta de abort).

**Contexto del canario (listado x86 de `_fn_0x2c9c0`, `code_002.s`):**

```
0x2c9cc: MOV RBX, [RIP+0x256e12d]   ; RBX = GOT de __stack_chk_guard
0x2c9d6: MOV RAX, [RBX]             ; guard
0x2c9d9: MOV [RBP-0x10], RAX        ; copia en el marco
0x2c9f0: CMP RAX, [RBP-0x10]        ; comparación
0x2ca35: → __stack_chk_fail
```

`0x2ca35` es el epílogo de `_fn_0x2c9c0` (la siguiente función empieza en `0x2ca40`). Es decir: el fallo
ocurre al **final** de esa función, no al principio, y el destino `0x2ca35` que aparece como `UNMAPPED`
coincide con ese punto — razón de más para mirar la comparación con depurador.

**Siguiente (P-D11):** con `lldb` + gdbstub, breakpoint en la dirección host de `_fn_0x2c9c0 + 0x30`
(el `CMP`) y volcar `x19` (RAX), `x25` (RBP) y `[guest + RBP - 0x10]`. Es el dato que falta para saber si
la copia del marco se corrompe (por ejemplo con nuestro `strncpy`) o si el guard leído cambia.
## Receta lista para P-D11 (breakpoint del canario)

```powershell
# 1) dirección host de la comparación
llvm-objdump -t out\me1_arm64.elf | Select-String '_fn_0x2c9c0'
#    _fn_0x2c9c0 = 0x403b5b48  ->  CMP en 0x403b5b78  (+0x30)

# 2) QEMU con gdbstub
qemu-system-aarch64 -M virt -cpu max -m 1024 -nographic -kernel out\me1_arm64.elf -s -S

# 3) lldb (fichero de comandos ASCII, sin BOM)
gdb-remote 1234
breakpoint set -a 0x403b5b78
continue
register read x19 x25 x28 x26
memory read --size 8 --format x 2 $x28+$x25-0x10
memory read --size 8 --format x 1 $x28+0x259aaf0
```

Nota de la última prueba: el breakpoint se resolvió correctamente
(`L_fn_0x2c9c0_loc_0x2c9c0 + 44`) pero el `continue` no llegó a dispararlo dentro de la ventana de 25 s
con el depurador conectado. Antes de repetir: comprobar si la ruta cambia con `-S`/gdbstub (p. ej. por
temporización) o poner además un breakpoint en `__stack_chk_fail` (`_shim_nid_Ou3iL1abvng`) como ancla.
---

## P-C6 (contratos del puente) y hallazgo de alineación

### Contratos corregidos (hallazgos de Codex, verificados por su test aislado)

1. **SHIM_RETURN**: el emisor hace `sub x26,#8` antes de cada `CALL`, y el camino del shim debe
   consumir ese retorno (`ctx->rsp += 8`), porque no se ejecuta ningún `RET` huésped. Faltaba en
   `_recomp_call_shim` y `_recomp_dispatch_external`: **cada llamada HLE filtraba 8 bytes** de pila
   huésped. Consecuencia observada: `POP RBX` leía la ranura equivocada → `RBX=0` → el guard del canario
   se leía en el offset 0 de la imagen (`0x6365786562696c2f` = `"/libexec…"`) y `__stack_chk_fail`
   saltaba. **Al corregirlo, el canario desaparece y el juego avanza.**
2. **`shim_args`**: reservaba 64 B y el snapshot escribía `x30` en `+64`, aliasando `shim_ret`. Por eso
   todos los `ra=` de la traza salían `0`. Ahora son 80 B (10 quads) y la traza muestra direcciones host
   reales (`ra=0x403b63f4`, …).
3. **Solapamiento q7 / fp-lr** en `_recomp_dispatch_external`: `q6/q7` en `sp+160` invadía `x29/x30` en
   `sp+176`. Marco reordenado a 208 B sin solapes (vectores 0..127, GPRs 128..191, fp/lr 192..207).

**Evidencia de Codex (P-C6):** `out/codex-shim/runs/run-zd6n4n9o/verification.json`, SHA del candidato
`3fa1d6dbc27e32a385d75cbfaed2c68cd7c097ab0ebc08cb25ec49c1dbe08f06` — ambas rutas con llamadas
consecutivas, RAX, RSP y snapshot sin solapamiento.

### Nuevo frente: accesos SIMD desalineados

Traza tras el arreglo: se supera `__cxa_atexit` y se llega a
`sceKernelGetProcessTimeCounterFrequency`, donde aparece:

```
Data Abort  ESR=0x25/0x96000061 (WnR=1, DFSC=0x21 alignment fault)
FAR=0x4bce7378   ELR=_fn_0x1488830+0x11c
```

`FAR - base_huésped = 0x2750F378`, dentro de la imagen, pero con `0x378 % 16 == 8`. Es un acceso de
16 bytes (SIMD) desalineado.

**Medido, no supuesto** (`tests/arm64/unaligned.c`, ejecutado en QEMU 11.1):

| CPU | store `q` desalineado | store `x` desalineado |
|---|---|---|
| cortex-a72 / a76 / a710 / neoverse-n1 / max | **fault** | OK |

Con `SCTLR.A=0` explícito sigue fallando: es bare metal con la MMU apagada, donde la memoria se trata
como *Device*, y los accesos desalineados a Device son UNPREDICTABLE. (En la consola, con MMU y memoria
Normal, un `ldr/str q` desalineado sí está permitido.)

**Solución adoptada: encender la MMU con RAM Normal cacheable.** Es lo que hace la consola, y está
medido: `tests/arm64/mmu_unaligned.c` mapea 0x00000000 como Device y 0x40000000..0x7FFFFFFF como Normal
WB inner-shareable con entradas de bloque de 1 GB, enciende `SCTLR_EL1.{M,C,I}` y **el mismo `str q`
desalineado pasa**. El runtime ya llama a `mmu_enable()` al arrancar.

Alternativa descartada de momento (queda implementada y opt-in vía `SPLIT_Q=1` en
`tools/macho_asm_to_elf.py`): partir cada `q<i>` en `d<2i>`+`d<2i+1>`. Es correcta pero añade ~500.000
instrucciones al corpus y multiplica el tiempo de ensamblado; con MMU no hace falta.

**Siguiente tras el reensamblado:**
1. Reconstruir y comprobar que el Data Abort de alineación desaparece y ver el nuevo frente.
2. Evaluar MMU con memoria Normal (WB, inner-shareable) + caches: reproduce la semántica de la consola
   (desalineado permitido) y es requisito de rendimiento. La división `q`→`2×d` se queda porque es
   correcta en ambos casos.
---

## P-D14 — MMU, tabla de nombres y el techo silencioso de 24 cruces

Tres cambios encadenados han movido la frontera de forma sustancial.

### 1. MMU con RAM Normal (resuelve la alineación de verdad)

`runtime/bare/pd3_entry.c` enciende la MMU al arrancar: 0x00000000 como Device (UART) y
0x40000000..0x7FFFFFFF como Normal WB inner-shareable, con entradas de bloque de 1 GB, `SCTLR_EL1.{M,C,I}`
y `A=0`. Validado por dos vías independientes: `tests/arm64/mmu_unaligned.c` y el harness de Codex
(P-C7, `out/codex-memory/runs/run-m88g3mhr/verification.json`), que además comprueba el caso negativo
(alias Device → fault de alineación).

Detalle que costó un ciclo: `_start` debe ser `naked`. Como función C normal, el compilador emitía
`stp x29,x30,[sp,#-0x20]!` **antes** de que existiera pila (`SP=0`), y el fallo aparecía como
`FAR=0xffffffffffffffe0`. Ahora fija `SP` y llama a `mmu_enable()` desde asm.

### 2. Tabla sitio→nombre generada desde el mapa de P-C2

`me1_import_by_entry()` no resolvía algunos sitios en runtime (por ejemplo `malloc` en `0x1cf4e80`).
`tools/gen_imports.py` emite ahora `import_names.c`: 697 entradas ordenadas y búsqueda binaria
(`me1_name_for`), que es la fuente primaria de nombres en `hle_dispatch`.

### 3. `MAX_HITS 24`: el techo que falseaba el diagnóstico

`host_shim_hit` hacía `if (hits >= MAX_HITS) return;` con `MAX_HITS 24`. A partir del cruce 25 **no se
despachaba ningún shim**: `malloc` devolvía 0 sin traza, y el juego ejecutaba su `UD2`
(`_fn_0x164a280`: `CALL malloc; TEST RAX,RAX; JE → UD2`). Ahora el tope es 2.000.000 (solo freno de
seguridad) y la traza se limita a las primeras 400 líneas. Corregido también el tamaño del huésped:
256 MB (antes 96), porque el juego pide bloques de 32 MB.

### Traza actual

```
[hle] malloc site=0x1cf4e80 rdi=0x8
[hle] malloc site=0x1cf4e80 rdi=0x20
[hle] malloc site=0x1cf4e80 rdi=0x2000000
[hle] wcslen / strncpy / scePthreadGetthreadid / scePthreadMutexInit ...
[ind] sample calls=2048 rip=0x8e7e90
```

- **>400 cruces** con nombres reales (antes 24), `malloc` funcionando, llamadas indirectas resolviendo
  destinos como `0x164a2a0` y `0x8e7e90`.
- Primer bloqueo nuevo tras eso: **translation fault** (`ESR 0x96000044`, DFSC=0x04) con puntero salvaje
  `FAR=0xfc49596018` y `ELR` dentro del runtime (`0x4007fe54`), señal de un offset huésped corrupto
  (~0xFC000000, compatible con un desplazamiento negativo mal calculado).

### Siguiente

1. Identificar la función del runtime en `ELR=0x4007fe54` (búsqueda de símbolo acotada, el ELF de 310 MB
   hace inviable volcar la tabla completa) y el cruce que le pasa el offset salvaje.
2. Revisar en los shims de copia (`memcpy`/`strncpy`/`memset`) la validación de rangos: hoy aceptan
   cualquier offset y fuerzan el fallo lejos de su origen.
### Precisión sobre el fallo actual (desensamblado)

`ELR=0x4007fe54` **no** es runtime C: es código huésped levantado con el patrón TSO del emisor:

```
4007fe30: mov  x16, x14
4007fe34: add  x16, x16, #0x18
...
4007fe50: add  x7, x28, x16
4007fe54: stlr x20, [x7]      <- FAR = x28 + x16 = 0xfc49596018
```

Es un `MOV [R14+0x18], R20` del juego con **R14 corrupto** (el offset resultante ≈ 0xFC000000, un
desplazamiento negativo). No es un fallo de la MMU ni de un shim de copia: es un registro de propósito
general del huésped que llega mal a esa función.

**Siguiente concreto:** localizar la función levantada que contiene ese `stlr` (búsqueda por firma en
`out/lift-elf` evitando volcar la tabla de símbolos de 310 MB), identificar quién llena `R14` antes
(probablemente una estructura devuelta por HLE que no rellenamos) y comparar con su valor esperado en la
ruta de shadPS4.
---

## P-D15 — contratos HLE en PASS y primer volcado de estado en el fallo

### Contratos de libc (P-C10 de Codex): 11/11 PASS

`python tools/check_hle_libc.py` pasa ahora los once contratos. Lo corregido en
`runtime/bare/libc_shims.c`:

| Fallo | Corrección |
|---|---|
| `strcpy-terminator` | el bucle no escribía el NUL final |
| `strcpy-unused-rdx` | usaba un RDX residual como límite; ahora ignora RDX por completo |
| `memmove-overlap-right` | con destino por delante del origen hay que copiar **hacia atrás** |
| `malloc-overflow` | `(n+15)` desbordaba y devolvía un bloque pequeño: se valida y devuelve NULL |
| `calloc-overflow` | `rdi*rsi` desbordaba: se comprueba antes de multiplicar |

(`malloc`/`memalign`/`aligned_alloc` comparten ahora la misma ruta validada.)

### Manejador de excepciones real

`runtime/bare/exceptions.S` + `exc_report()`: vectores (`VBAR_EL1`) que guardan `x0-x30` y
`exc_report()` imprime `ESR/FAR/ELR/SPSR` y los 31 registros. Antes sólo había un bucle en `0x200`
y se perdía el estado. Esto convierte cada fallo en evidencia utilizable.

### Primer fallo real, con registros

```
[exc] ESR=0x96000044 FAR=0xfc49597018 ELR=0x40081898 SPSR=0x400003c5
x6=0x4bc3b4d0   x7=0xfc49597018(x28+x16)   x12=0x3000080  x13=0x2faff60
x14=0xfbffffc000  x15=0xfbefffbfff  x16=0xfbffffc018  x20=0xfbffffc010  x24=0xfbffffc028
x25=0x2faff98  x26=0x2faff38  x27=0x2fef000  x28=0x4959b000  x30=0x4008183c
```

Lectura: `x20 = x14+0x10`, `x24 = x14+0x28`, `x16 = x14+0x18` — el código está rellenando campos de
una estructura apuntada por **R14**, y `R14 = 0xFBFFFFC000` no es una dirección válida (equivale a
`2^42 - 0x400004000`; el store resultante cae en `0xfc…`, que la MMU no mapea). `R14` es
*callee-saved* en x86, así que su valor viene de más arriba en la cadena de llamadas.

**Siguiente paso (P-D16):** localizar quién escribe `R14` con ese valor. Dos candidatos concretos y
comprobables:
1. Un shim HLE que devuelve un puntero/tamaño que el juego usa como base de la estructura (p. ej. una
   función de sistema/tiempo a la que pedimos un contador y recibimos 0 o basura).
2. `R12-R15` del huésped son *callee-saved* en x86 pero *caller-saved* en AAPCS64: hay que confirmar
   que **todas** las rutas host que pueden llamarse desde el huésped los preservan
   (`_recomp_call_shim`, `_recomp_dispatch_external` y `_recomp_indirect_*`); el puente directo de
   `JUMP_SLOT` (vía `br x1`) es la ruta más sospechosa.

El instrumento para decidirlo ya existe: `tools/probe_cmp.py` inserta sondas sin alterar banderas ni
registros; se puede usar una sonda que registre `x14` en cada paso de la función y volcar la ranura al
llegar al manejador de excepciones.
---

## P-D17 — el bloqueo actual, identificado con precisión

### Cadena completa del fallo anterior (resuelto)

El Data Abort de `R14` no era un puntero huésped corrupto: era una **ruta de aborto deliberada** del
binario. En `_fn_0x281b0`:

```
0x28270: MOV R15, 0xfbefffbfff      ; dirección veneno, constante del binario
0x2827e: LEA R14, [R15+0x10000001]  ; = 0xFBFFFFC000
0x282de: MOV [R14+0x18], RBX        ; el store que provocaba el abort
```

y el salto a ese bloque es `0x28237: CMP [0x2646958], 0` / `0x28246: JE → veneno`. Es decir: si el flag
de "inicializado" vale 0, el juego **aborta a propósito**. Forzando ese flag a 1, el fallo desaparece.
Ese flag lo pone una inicialización que aún no reproducimos (candidato: `_init_env`, hoy un stub).

### El bloqueo que queda: bucle de espera por un hilo que no existe

Con el fallo resuelto, la ejecución **no cae**, pero se queda girando. Muestreo por gdbstub y contador de
cruces lo localizan:

```
[hot] hits=200000 name=sceKernelUsleep site=0x1cf4a00
CPU: 200 % sostenido, sin excepciones y sin más shims distintos
```

El juego está en un **bucle `usleep` esperando que otro hilo produzca algo**. Nuestro `sceKernelUsleep`
retorna de inmediato, así que la espera se convierte en giro a plena velocidad. No hay
`scePthreadCreate` todavía porque el motor ya intenta esperar antes de crear sus workers, o los crea por
una ruta que aún no alcanzamos.

**Siguiente pieza de arquitectura: hilos cooperativos (fibras).** Sin ellos, cualquier espera entre hilos
es un bucle cerrado. Plan concreto:
1. Contexto por hilo: pila huésped propia, pila host propia, `x19-x28`, `x30`, `NZCV`.
2. `scePthreadCreate`: crea el contexto y lo marca ejecutable (no arranca en línea).
3. `scePthreadJoin` / esperas bloqueantes (`usleep`, `MutexLock` con dueño, `CondWait`): ceden el turno
   al siguiente hilo ejecutable en vez de girar.
4. Cuando no queden hilos ejecutables, ceder al *idle* (o a un `wfe`), no girar.

### Instrumentos que ya están y no había antes

- `exceptions.S`: vectores con `VBAR_EL1`, volcado de `x0-x30` + ESR/FAR/ELR/SPSR.
- Simbolizador de direcciones huésped en el propio manejador (`_fn_0x…+0x…`).
- Muestreo de PC por gdbstub (probado: localizó el giro en `host_shim_hit`).
- `tools/probe_reg.py`: sondas de registro en la entrada de una función, sin alterar estado.
- `[hot]` cada 200.000 cruces: nombre + sitio del shim martilleado (localizó `sceKernelUsleep`).
- `[ind] … last=<shim>` en cada muestra de llamadas indirectas.

### Estado del artefacto

`out/me1_arm64.elf` (311 MB), reconstruible en ~4,6 s con `scripts/build-runtime.ps1`. Sin excepción de
CPU en corridas de 20-40 s; 11/11 contratos HLE en PASS; MMU con memoria Normal; allocator con lista de
libres (el bump se agotaba y provocaba otro bucle de reintento).
---

## P-D20 — fibras cooperativas: el motor arranca su pool de hilos

### Lo que se implementó

`runtime/bare/threads.c` + `threads.S`: hilos cooperativos con contexto completo por hilo
(`x19-x30`, SP de host, NZCV, `q0-q31`), pila huésped de 1 MB y pila host propia. Scheduler
round-robin con el **hilo principal como un slot más**, preempción ligera (cesión cada 500 cruces) y
cambio directo al hilo recién creado (si no, un bucle huésped sin llamadas HLE lo dejaba sin arrancar).

También en esta tanda:
- **TLS keys** (`scePthreadKeyCreate/SetSpecific/Getspecific`) reales, por hilo.
- **Semáforos** (`sceKernelCreateSema/SignalSema/WaitSema`) con contador.
- **Equeue** (`sceKernelCreateEqueue/WaitEqueue`): espera acotada que cede el turno.
- **Memoria directa** (`sceKernelGetDirectMemorySize/AllocateDirectMemory/MapDirectMemory/
  SetVirtualRangeName`): arena de 128 MB en `0x08000000`, identidad físico=virtual.
- `shim_args` ampliado a 20 quads para llevar **r8 y r9** a los shims (los necesitaba la memoria
  directa: el 6.º argumento va en r9).
- `putc_uart` con espera **acotada**: si la UART deja de aceptar bytes, se descarta el carácter en vez
  de comerse la CPU (se observó el 99 % de las trazas dentro de ese bucle).
- Muestreo `[ind]` desactivable (`recomp_sample_enabled`): imprimía cada 1024 llamadas indirectas y
  **lastraba la ejecución**.

### Resultado medido

```
[thr] created slot=0 .. slot=9   (10 hilos del motor, dos entry points distintos)
[new] scePthreadCreate … sceKernelCreateSema … sceNetInit
[new] sceKernelGetDirectMemorySize → AllocateDirectMemory → MapDirectMemory
[new] sceFiosInitialize → sceFiosIOFilterAdd → sceFiosDirectoryExistsSync → sceFiosFHOpenSync
[new] sceSystemServiceParamGetInt … _Towctrans
```

El juego ha pasado de ~31.000 a ~35.900 cruces, con **10 hilos activos**, y ha llegado a **abrir
ficheros**. El fallo actual es un Data Abort con puntero basura (`FAR=0x63657865abc3ac8f`, ASCII
"…exe…" usado como dirección) en `_fn_0x…+?` — consecuencia de que Fios devuelve éxito sin rellenar el
handle de fichero.

### El muro que viene: Fios necesita datos reales

Fios es E/S de ficheros: el motor quiere leer los `.xxx` y `.tfc` del juego. Nuestro runtime corre
**dentro** de QEMU (bare metal), así que no puede abrir ficheros del host. Las opciones son:

1. **Virtio-blk**: exponer un disco con los ficheros del juego (`-drive file=...,if=none`) e implementar
   el driver virtio en el runtime (~600 líneas) y Fios encima. Es lo que permite seguir en QEMU.
2. **Empotrar un subconjunto** en el ELF (solo válido para pruebas pequeñas; el juego son 14 GB).
3. **Saltarse QEMU**: en Switch 2 real, Fios se implementa sobre `libkaihen`/fsldr, que sí da acceso al
   sistema de ficheros de la consola. Es el camino de producción.

El orden natural: (1) para depurar en QEMU, y (3) cuando toque hardware. Después de Fios, la GPU
(driver GNM + backend Vulkan) es lo que queda para ver un frame.
---

## P-D21 — motor con 10 hilos; siguiente muro: Fios y un puntero host filtrado

### Dónde está exactamente el fallo actual

```
ESR=0x96000004 (translation fault, write)  FAR=0x63657865abc3ac8f
ELR=0x41715804  →  _fn_0x6b6490, etiqueta 0x6b71f0 + 0x13c   (formateo de cadenas)
x19 = 0x6365786562696c2f   →  los 8 primeros bytes de la imagen: "/libexe"
x2  = 0x495a29d0           →  puntero HOST (base huésped + 0x29d0)
x28 = 0x495a4000           →  base huésped
```

Lectura: el juego ha leído los **bytes de la cadena del intérprete** (`/libexec/ld-elf.so.1`, que vive en
el offset 0 de la imagen) y los está usando como dirección. Y en un registro scratch hay un **puntero
host** (`guest + 0x29d0`), no un offset huésped.

El ring buffer de los últimos cruces antes del fallo:

```
wcsstr → wcscmp → wcslen → wcslen → wcsstr → vsnwprintf_s → free → free
```

Es decir: construcción de cadenas (UE3 usa `wchar_t` de 2 bytes) y dos `free`.

### Lo que ya se descartó con experimentos

- **`free`/`realloc` con punteros inválidos**: se validan contra el rango del heap. Sin cambios en el fallo.
- **`vsnwprintf_s`/`sprintf` devolviendo 0 sin escribir**: ahora escriben cadena vacía terminada. Sin cambios.
- **`_Towctrans`/`towlower`/`towupper`**: identidad. Sin cambios.
- **Fios con éxito falso** (handle sin inicializar): ahora devuelve `NO_SUCH_FILE` coherente y rellena las
  salidas con 0. Sin cambios en el fallo (el motor no muere ahí).

### La pista que queda abierta

Un **puntero host en un registro scratch huésped** (`x2 = guest + 0x29d0`) y bytes de la imagen usados
como puntero apuntan a que alguna ruta devuelve una **dirección host** donde el huésped espera un
**offset** (o al revés). Candidatos a revisar, en orden:

1. Los shims que devuelven punteros derivados de `gmem()` en vez de offsets (revisar uno a uno).
2. `me1_dispatch_external` / `recomp_lookup_guest`: si devuelven una dirección host al huésped en algún
   camino (el contrato dice que los slots de función deben llevar **identidad huésped**).
3. La ruta de `vsnwprintf_s`: si el motor espera un puntero de buffer y recibe otra cosa, el `free`
   posterior recibe basura.

### Estado del motor (medido en esta ronda)

- **10 hilos** del motor creados y arrancados (dos entry points).
- Secuencia alcanzada: `scePthread*` → `sceKernelCreateSema` → `sceNetInit` →
  `sceKernelGetDirectMemorySize/AllocateDirectMemory/MapDirectMemory` → **`sceFiosInitialize`** →
  `sceFiosDirectoryExistsSync` → `sceFiosFHOpenSync` → `sceSystemServiceParamGetInt` → `_Towctrans`.
- ~35.900 cruces, sin excepciones hasta el fallo descrito.
---

## Handoff (estado tras las rondas 1-22 del objetivo "menú renderizado")

**Lo que funciona y está verificado**
- 10 hilos cooperativos del motor (contexto completo, pilas host/huésped, round-robin, preempción).
- Memoria directa en arena propia (`0x08000000+`), separada de la imagen tras corregir el alias.
- Fios inicializado; `/app0/OrbisTOC.bin` servido desde blob empotrado, **hash idéntico al del dump**.
- Manejador de excepciones con volcado de registros, simbolización host→huésped y ring de últimos cruces.
- Instrumentos: `probe_reg.py`, `probe_cmp.py`, gdbstub, `[hot]`, `[new]`.

**El fallo actual, con evidencia**
- `_fn_0x6b6490+0x2064`: store con base `RDX=0`, índice con bytes de la imagen, `FAR` ASCII.
- Su struct (`0x0b943ce0`) tiene puntero/tamaño de datos **a cero** y texto ancho alrededor.
- El motor **solo toca 4 funciones Fios** y nunca lee: la cadena de datos no es Fios.

**Siguiente paso concreto**
Identificar qué objeto debía rellenar ese archivo (cargador de paquetes UE3 / `_init_env`), no la capa de
ficheros. Con el gdbstub ya probado, la vía es: breakpoint en el creador del struct (`0x0b943ce0`) para ver
quién lo asigna y con qué campos.

**Distancia al menú**: sin GPU (GNM/Vulkan) y sin carga de assets real; el motor ni siquiera dibuja un clear.
No hay evidencia de que estemos cerca.
---

## P-D35 (Claude, 2026-11-18) — el bloqueo del serializer era una cadena de bugs del runtime; el motor ya carga configuración y texturas

Hilo seguido desde el handoff (struct del serializer a cero). Cada eslabón está medido en `out/r33..r62.txt`.

| # | Bug (runtime) | Síntoma | Fix |
|---|---|---|---|
| 1 | `sceKernelMapDirectMemory` leía la dirección de **R9** (alineación, 0x200000) en vez de **R8** | mapeo directo dentro de la imagen | R8; MapFlexibleMemory asigna de la arena |
| 2 | `AllocateDirectMemory` convertía >128 MB en 4 KB; heap sin límite atravesaba pilas de hilos y arena directa | el juego mapea 184 MB y sub-asigna encima del heap | ventana huésped 1 GB: heap 0x10000000-0x30000000, directa 0x30000000-0x40000000, QEMU `-m 2048`, MMU l1[2] |
| 3 | `scePthreadGetthreadid` escribía el id en `[RDI]` (no tiene argumentos) | pisaba la vtable de `GFileManager` (0x2777c00) → llamada a 0 → NULL deref (el FAR "/libexe…") | devuelve el id en EAX |
| 4 | Fios con firmas erróneas (out-ptrs desde RDI, `GetSizeSync` devolvía 0, cualquier ruta = TOC) | lector nulo | Fios2 reescrito: firmas reales, tabla + **semihosting** (ficheros del dump), directorios sobre un índice generado (`tools/gen_filelist.py`), ops asíncronas, errores 0x8082xxxx (confirmado: el juego compara con 0x80820008) |
| 5 | `vsnwprintf_s` era un stub que escribía `L""` | rutas `"/app0/" + ""` | printf ancho real (`wpf_format`, va_list SysV, `%s` ancho/estrecho autodetectado), test host 8/8 |
| 6 | 152 importaciones de libc sin implementar devolvían 0 (wcsstr/wcschr/wcscat/strchr/strstr/strcat/strtol/ctype…) | "no encontrado"/NULL en todas partes | implementadas las de cadenas, ctype (`_Getpctype/_Getptolower/_Getptoupper`), `_Towctrans`, `_Iswctype`, `strtol` & co. |
| 7 | **`realloc` llamaba a `malloc` con los registros del llamador** (tamaño = puntero viejo) → NULL al crecer | FString con `Data=NULL` escribía en guest 0: formatos `??????%lsGame\`, `BIOeGame`, `(null)` | copia de args con `RDI=size`; `free` sólo acepta bloques del heap |
| 8 | `wcscpy` no copiaba el terminador | `BIOe` en vez de `BIO` | corregido |
| 9 | **`shim_args` global compartido entre hilos cooperativos**: un cambio de contexto (preempción cada 500 cruces, o shims que ceden: usleep/WaitEqueue/semáforos) hacía que un shim se ejecutara con los argumentos de otro hilo | el `memcpy` del lector de Coalesced se ejecutó con los args de `usleep` → archivo roto → 16 de 17 ficheros de config vacíos → toda la config/localización fallaba, `Paths` vacío, "Failed to find textures.tfc" | `host_shim_hit` copia los args a un array local antes de nada; `UNMAPPED` devuelve 0 |

Estado medido tras P-D35 (`out/r62.txt`): TOC parseado (3139/5579), `Coalesced_INT.bin` leído y **deserializado completo** (17 ficheros, hash de `GConfig` verificado contra una implementación de referencia en Python: `out/scan/strihash.py`), el motor encuentra y abre los 16 `*_Init.tfc`, resuelve localización. Siguiente fallo: `[ind] UNMAPPED rip=0xc0bdc4` seguido de un data abort en `_fn_0x1652860+0x2014`.

Herramientas nuevas: `tools/probe_at.py` + `runtime/bare/probe.S` (sonda en mitad de función con todos los registros, sin alterar estado ni flags), `tools/gen_filelist.py`, `tests/hle/wprintf_test.c` (printf/strings/ctype/realloc en host), `out/scan/*.py` (xrefs RIP-relativos, xrefs de CALL, llamadas por función). `scripts/run-runtime.ps1` se niega a ejecutar un ELF más antiguo que las fuentes (una build fallida dejaba el ELF anterior).

## P-D36 (Claude, 2026-11-18) — lifter sin tope, libm, preempción: el motor llega a VideoOut, pads y trofeos

| # | Problema | Efecto | Fix |
|---|---|---|---|
| 1 | El CFG de PS4Recomp cortaba `fn_b3f130` (1,3 MB, código de registro generado de UE3) al llegar a 131072 instrucciones; los bloques no decodificados se convertían en `_recomp_indirect_jump` a la nada | `[ind] UNMAPPED rip=0xc0bdc4` y fallo en `_fn_0x1652860` | `maxFnInsts = 1<<20` en `pkg/disasm/cfg.go` (C:/src/PS4Recomp, binario anterior en `ps4-recomp.pre-cap.exe`); re-lift: 70.119 funciones, **0 cap hits**; corpus anterior en `out/lift.pre-cap` |
| 2 | Matemáticas (sin/cos/pow/atan2/exp/log/fmod/strtod/…) devolvían 0 sin tocar XMM0 ⇒ `sin(x)=x` | física/animación/render incorrectos | `runtime/bare/libm_shims.c` (libm propia freestanding), trampolín captura XMM0-7 y devuelve en d0 (`shim_fret_set/bits`); `tests/hle/libm_test.c`: 378 comprobaciones vs libm del sistema, 0 fallos |
| 3 | `sceKernelGetProcessTimeCounterFrequency/Counter/Time` (sin argumentos) escribían en `[RDI]` | vtable de un allocator = 0x3b9aca00 (1 GHz) → llamadas a 0 | devuelven en RAX; `ClockGettime` usa RSI; `GetDirectMemorySize` devuelve; `scePthreadGetname` escribe en RSI; `WaitEqueue` cuenta en RCX |
| 4 | **Planificación sólo cooperativa**: un hilo en espera activa sin cruces HLE congelaba el juego | se paraba en ~1,23 M cruces | **preempción por timer** (CNTP PPI 30 + GICv2, 2 ms), IRQ con contexto completo, sólo se cede si ELR está en el corpus (`__lift_begin/__lift_end`), round-robin real, estado IRQ por hilo |
| 5 | Ciclo de vida de hilos: máx 16, hilos terminados no liberaban slot, `yield` resucitaba hilos DONE, slot 0 compartía TLS con main | `CreateThread("RenderingThread")` devolvía NULL | THREAD_MAX 48, TLS i+1, detach/join liberan, yield no resucita |
| 6 | 152 importaciones sin implementar (cont.) | — | printf estrecho (`snprintf/vsnprintf/sprintf_s/printf`→UART), `qsort` (callback huésped vía `call_guest_cb`), `std::_Execute_once`, event flags, time/clock/localtime/mktime/rand, `sceLibcMspace*`, `sceKernelGetTscFrequency` |
| 7 | Coste por cruce HLE (2 escaneos lineales + cadena de `str_eq`) | `_Towctrans` era el 65 % de los cruces | caché sitio→nombre, fast path para `_Towctrans/wcslen/strncasecmp/strcasecmp/strrchr` |

Medido (`out/r71.txt`, 420 s): **69 M cruces sin excepción**, 17 hilos; el motor pasa VideoOut (`Open/AddFlipEvent/RegisterBuffers`), `scePadInit/Open`, `sceUserService*`, NP Toolkit y `sceNpTrophy*`, y queda en un bucle dominado por `scePthreadCondWait` + `sceUserServiceGetEvent`. Siguiente: entregar eventos de flip/vblank por equeue y modelar el camino GNM (submit + EOP).

## P-D37 (Claude, 2026-11-18) — Oodle nativo: los paquetes ya cargan y el motor emite el primer frame

**Diagnóstico.** `OODLE ERROR : corruption : from_ptr+2 <= from_end` al cargar `Core.xxx`. Los bytes leídos (bloque Leviathan de 0x61ff → 0x32dfc en 0x95+0x18) son correctos: se descomprimen bien en el host. Por tanto el fallo está en el decodificador **traducido** (`_fn_0x43e70` = `OodleLZ_Decompress`: firma (comp, compLen, raw, rawLen, fuzz, crc, verb, decBufBase, decBufSize, fpCallback=[RBP+0x28], …) y contiene la cadena "OodleLZ_Decompress failed (%d != %d)"). La instrucción concreta que el lifter traduce mal queda pendiente (ver "pendiente").

**Solución (HLE de función interna).** Sustituir la función traducida por un decodificador nativo:
- `runtime/bare/ooz/` = decodificador de [powzix/ooz](https://github.com/powzix/ooz) (GPL-3.0, sólo la parte de decodificación de `kraken.cpp`), con `stdafx.h` propio que reimplementa con *vector extensions* de clang los intrínsecos SSE2/MSVC que usa ooz (mismo código en host x86 y en aarch64 bare-metal). LZNA/Bitknit no se usan en LE y se rechazan.
- `runtime/bare/ooz/ooz_glue.cpp`: `me1_ooz_decompress()` (tolera bytes de fuente sobrantes como Oodle; guarda/restaura los 64 B que ooz puede escribir tras `dst_end`), pool fijo de 8 decodificadores.
- `runtime/bare/oodle_hle.S`: stub con la convención de una función traducida (args en x24/x23/x22/x21, guarda x8-x18, RAX=x19, hace el `RET` huésped `x26 += 8`). `runtime/bare/oodle_hle.c`: puente + `memcpy/memmove/memset` (el runtime no tenía).
- `tools/patch_hle_fn.py`: inserta `b me1_oodle_hle` como primera instrucción de `_fn_0x43e70` en `out/lift-elf/code_004.s` (idempotente; `build-runtime.ps1` lo aplica y reensambla sólo ese chunk). Sirve para cualquier otra función que haya que reemplazar.

**Dos trampas en ooz con clang (no en el juego):**
1. Mi primera cabecera declaraba `__m128i` con `aligned(16)` → `memcpy` desde un `__m128i*` permitía asumir alineación → crash a -O1. Las cargas/almacenes toman `void*`.
2. ooz original **es incorrecto con clang -O2** (también el `ooz.exe` original): en `Leviathan_ProcessLz<LamSub>` las copias LZ solapadas (`copyfrom = dst + offset`, `COPY_64`/`COPY_64_ADD`) se reordenan (SLP vectorizer en x86, machine-scheduler en aarch64; localizado con `-mllvm -opt-bisect-limit`). Barreras de compilador en `COPY_64`/`COPY_64_ADD` lo corrigen a -O2/-O3 en ambas arquitecturas.

**Validación.**
- `tests/hle/ooz_test.cpp` (host): bloque de referencia + todos los chunks UE3 (tag 0x9E2A83C1) de 102 paquetes reales: **2.916 bloques, FNV por fichero idéntico** al de [oozextract](https://docs.rs/crate/oozextract) (port Rust independiente, `C:/src/ext/oozref`).
  `clang++ -O2 -std=c++14 -fno-strict-aliasing tests/hle/ooz_test.cpp -o out/ooz_test.exe && out/ooz_test.exe out/oodle/core_blk0.ooz out/oodle/rust.out <pkg.xxx>...`
- Autotest al arrancar en ARM64 (`me1_oodle_selftest`, bloque embebido `data/oodle/core_blk0.bin`): `[oodle] selftest PASS fnv=0x498bb57539ff089e`. `OOZ_OPT` en el entorno cambia las flags de ooz en `build-runtime.ps1`.

**Resultado** (`out/r87.txt`, 480 s): **46,6 M cruces sin excepción**, sin errores Oodle ni `Bad name index`; el motor carga Core/Engine/Startup_INT/BIOC_Materials/SFX*, ejecuta compute (`sceGnmDispatchDirect`), dibuja (`sceGnmDrawIndex/DrawIndexAuto`), `sceGnmSubmitCommandBuffers` + `SubmitDone`, **`sceVideoOutSubmitFlip`** (primer frame enviado) y empieza a leer `RefShaderCache-Orbis.xxx` (227 MB).

**Pendiente.** (a) Encontrar la instrucción mal traducida del Oodle huésped (afecta probablemente a más código): difftest por instrucción sin Rosetta, p. ej. con [x86testdata](https://github.com/ZehMatt/x86testdata) o los tests ASM de FEX. (b) El renderer: los command buffers GNM aún no se ejecutan.

### P-D37b — difftest del lifter en Windows + QEMU: 8 bugs del traductor corregidos

La herramienta de PS4Recomp `cmd/lifter-difftest-asm` (muestrea las instrucciones que el lifter traduce del propio juego, una por firma, y ejecuta la instrucción x86 real y su traducción desde los mismos estados) sólo funcionaba en macOS con Rosetta 2. Port en `tools/difftest/`:
- **x86 nativo** en Windows (`native_win.c`): `VirtualAlloc` a la dirección fija, manejador de excepciones vectorizado que reanuda en `nt_recover`, stubs con `sysv_abi`, conversión manual de 80 bits (en Windows `long double` = double). `fix_native.py` pasa el asm Mach-O a COFF.
- **ARM64** en QEMU virt bare metal (`asm_bare.c`): MMU identidad (RAM Normal WB), vector que recupera fallos, resultados por semihosting.
- Generador `C:/src/PS4Recomp/cmd/lifter-difftest-me1` (= upstream con scratch en 0x60000000). `compare.py --real-x86` desactiva las tolerancias específicas de Rosetta (flags de CMPXCHG, signo de NaN en HSUB/ADDSUB).
- Todo junto: `bash tools/difftest/run.sh` (≈3 min; 5.134 pruebas × 8 estados, del listado completo de ME1).

Resultado inicial: 18 fallos reales en 8 opcodes; tras corregir el lifter (`pkg/lifter`, comentarios `me1:`): **0/5134**.

| Instrucción | Bug | Corrección |
|---|---|---|
| (V)PHMINPOSUW | con dst == src se escribía `dst.h[0]` antes de buscar el índice → índice siempre 0 | escribir tras la búsqueda (`arm64_lifter_ext.go`) |
| (V)PHSUBD | `trn1/trn2` → lanes {a0-a1, a0-a1, …} | `uzp1/uzp2` |
| VPERMILPD ymm, imm | la mitad alta usaba los bits 0-1 del imm en vez de 2-3 | (`arm64_lifter_simd.go`) |
| VRCPSS d, s1, s2 con d == s2 | copiaba s1 en d antes de leer s2 | recíproco primero |
| VCMPPS/PD/SS/SD imm ≥ 8 | `pred = imm & 7`: TRUE_UQ → ORD, EQ_UQ → EQ, GE_OS → LE… | 16 predicados AVX |
| (V)CVT(T)PS2DQ / CVTDQ2PS, mem 256 bits | la mitad alta de un operando de memoria **nunca se cargaba** | carga a v28 (`arm64_lifter_fp.go`) |
| (V)CVT(T)PS2DQ, origen en memoria | la máscara NaN se escribía en v30 = el propio operando | copiar a v29 antes |
| (V)CVT(T)PS2DQ ymm13-15 | la mitad alta (v29-v31) se pisaba con el scratch de la mitad baja | copiar a v28 antes |

Falsos positivos del arnés resueltos: CMPXCHG (compare.py esperaba los flags invertidos de Rosetta) y FLD m80 de un pseudo-infinito (el x86 lo carga tal cual; se modela como el indefinido, igual que el lifter).
`tools/macho_asm_to_elf.py` tiene una opción `SPLIT_Q` desactivada que sería incorrecta en AArch64 (`q<i>` no es `d<2i>:d<2i+1>`); queda marcada para no activarla.

PS4Recomp anterior: `C:/src/PS4Recomp/ps4-recomp.pre-difftest.exe`; corpus anterior: `out/lift.pre-difftest`, `out/lift-elf.pre-difftest`.

## P-D38 (Claude, 2026-11-18) — driver GNM: los command buffers dejan de estar vacíos

Hasta ahora **ninguna** de las 95 importaciones `sceGnm*` estaba implementada: devolvían 0 sin escribir nada, así que el motor "dibujaba" en command buffers vacíos y ninguna etiqueta de fin de pipe (EOP) se escribía nunca.

`runtime/bare/gnm/gnm_driver.c` (enganchado en `hle_dispatch` antes de libm):
- **Escritores PM4** portados de shadPS4 `gnmdriver.cpp` (GPL-2.0+, caminos PS4 base, no Neo), con las mismas comprobaciones de tamaño: `DrawIndexAuto/DrawIndex/DrawIndexOffset/DrawIndirect/DrawIndexIndirect`, `Set/UpdateVsShader`, `Set/UpdatePsShader350`, `SetCsShaderWithModifier`, `DispatchDirect/Indirect`, `DrawInitDefaultHardwareState350` (+ `ClearContextState`), `DrawInitToDefaultContextState400`, `DispatchInitDefaultHardwareState`, `Set/ResetVgtControl`, `InsertWaitFlipDone`, marcadores push/pop/set, `GetGpuCoreClockFrequency` (800 MHz). Secuencias de init generadas en `gnm/gnm_init_seq.h`.
- **Mini command processor** en `sceGnmSubmit*`: recorre DCB y CCB, sigue `INDIRECT_BUFFER`, aplica los efectos de memoria que la CPU espera (`EVENT_WRITE_EOP`, `RELEASE_MEM`, `EVENT_WRITE_EOS`, `WRITE_DATA`) y cuenta draws/dispatches (`[gnm] submits=… draws=… labels=…`).
- **Captura**: los 12 primeros submits se escriben en `out/gnm/submit_NNN_K_{dcb,ccb}.pm4` por semihosting; `[vo] RegisterBuffers` registra direcciones y atributos de los framebuffers (`out/gnm/videoout_attr.bin`).
- `tools/pm4_dump.py`: decodificador PM4 para esas capturas (opcodes, registros con `--regs`, marcadores como texto, draws).

Build: `scripts/assemble-lift-parallel.sh` ensambla el corpus en paralelo (el `.ps1` secuencial tardaba >1 h tras un re-lift).

**Resultado P-D38** (`out/run.txt`, corpus re-liftado con el lifter corregido): `[oodle] selftest PASS`; el motor registra 2 framebuffers (`0xa520000`, `0xad20000`) y envía submits reales con flip. Submit 0: 9.796 B de PM4 bien formado (`bad=0`): `CLEAR_STATE`, 581 escrituras de registros, 18 `DISPATCH_DIRECT` (90×51 grupos, post-proceso a pantalla completa) con `DMA_DATA`, fences `EVENT_WRITE_EOS` + `WAIT_REG_MEM` sobre esas mismas etiquetas (ahora se escriben), 6 `EVENT_WRITE_EOP`, y 2 draws (`DRAW_INDEX_AUTO` de 4 vértices y `DRAW_INDEX_2` de 6 índices: quads de composición). Submits siguientes alternan 5.444 y 8.716 B por frame. Pendiente: la decodificación de `SceVideoOutBufferAttribute` da valores raros (pixelFormat 0x122e0318, width 0): revisar el registro del argumento.

## P-D39 (Codex, 2026-11-18) — VideoOut corregido y atributos de framebuffer validados

Se implementó `sceVideoOutSetBufferAttribute` y se corrigió la convención de
argumentos del puente x86-64→ARM64. R8/R9 del huésped se conservan en
`shim_args[10]/[11]` (x8/x9); el séptimo argumento (`pitch`) está en
`[guest RSP+8]`. `RegisterBuffers` ahora toma el atributo desde R8 y
`SubmitFlip` el índice desde RSI.

Validación en el runtime reconstruido (`out/run.txt`):

```
pixelFormat = 0x88740000
tiling      = 0
width       = 1920 (0x780)
height      = 1080 (0x438)
pitch       = 1920 (0x780)
SubmitFlip: buffer 1, 0, 1, 0
GNM: bad=0; sin excepción durante 60 s
```

El ELF actualizado es `out/me1_arm64.elf`. El siguiente bloqueo sigue siendo
ejecutar los PM4 capturados mediante un backend Vulkan para producir una imagen.

## P-D40 (Codex, 2026-11-18) — captura completa de un frame y lector de replay

Se cambió temporalmente `FULLCAP_AT` a 20 para capturar un frame estable sin
esperar cientos de submits. La ejecución produjo:

```
out/gnm/frame.me1cap: 556148024 bytes
header: ME1FRAME v1, submits=1, ranges=3
DCB: guest 0x40151000 + 0x220c
rangos: image 0x400000..0x9000000, heap 0x10000000..0x18e624d0,
        direct 0x40000000..0x4f800000
```

El tamaño esperado y el tamaño real coinciden exactamente. El DCB contiene
18 `DISPATCH_DIRECT`, 2 draws (`DRAW_INDEX_AUTO` y `DRAW_INDEX_2`), 124
escrituras de shader, 57 escrituras de contexto y 23 DMA. Los registros de
shader apuntan a `0xa403900` y `0xa403800` dentro del snapshot.

`tools/framecap.py` valida la cabecera, resuelve direcciones huésped dentro de
los rangos capturados y extrae DCB/CCB para el reproductor host:

```
python tools/framecap.py out/gnm/frame.me1cap --extract-dir out/gnm/frame20
```

El siguiente trabajo ya puede hacerse offline sobre este fixture: cargar el
estado PM4, localizar los shaders y conectar el command processor de Liverpool
de shadPS4 con un backend Vulkan mínimo.

## P-D41 (Ejecutor 2, 2026-11-18) — inyección de botones del pad virtual

`scePadRead`/`scePadReadState` leen `ScePadData.buttons` del buzón que el runtime
mantiene en `guest + LIBC_TABLES_OFF + 0x3000` (`0x0c003000` en AArch64). La API host
`me1_pad_set_buttons(mask)` y el buzón son la misma memoria; los cambios de máscara se
registran como `[pad] buttons=0x...` en `out/run.txt`.

`tools/send_pad_input.py` localiza el símbolo `guest` en el ELF, suma el offset del
buzón y escribe la máscara por el gdbstub de QEMU:

```
powershell -File scripts/run-runtime.ps1 -Seconds 60 -Gdb 1234
python tools/send_pad_input.py --buttons cross,up        # 0x4010
python tools/send_pad_input.py --mask 0                  # soltar
```

La comprobación automática compila `tests/arm64/pad_inject.c` junto con
`runtime/bare/libc_shims.c`, lo ejecuta en QEMU con gdbstub y verifica los cuatro
estados (neutral → Cruz+Arriba → Círculo+Abajo → liberación) con `scePadRead`:

```
python tools/send_pad_input.py --demo
neutral: PASS (buttons=0x00000000)
cross+up: PASS (buttons=0x00004010)
circle+down: PASS (buttons=0x00002040)
release: PASS (buttons=0x00000000)
pad injection demo: PASS (mailbox 0x4c03d000)
```

El contrato host determinista, que usa directamente `me1_pad_set_buttons()` y
`scePadRead` sin QEMU, se ejecuta con:

```
python tests/test_pad_input.py     # exit 0 y "pad-contract: PASS"
```

Máscaras: Cruz `0x4000`, Círculo `0x2000`, Cuadrado `0x8000`, Triángulo `0x1000`,
Arriba `0x10`, Abajo `0x40`, Izquierda `0x80`, Derecha `0x20`, L1 `0x400`, R1 `0x800`,
L2 `0x100`, R2 `0x200`, Options `0x8`.
