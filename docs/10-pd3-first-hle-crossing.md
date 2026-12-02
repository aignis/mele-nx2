# P-D3 — primera entrada real con imagen huésped y primeros cruces HLE

**Fecha:** 2026-11-17 · **Responsable:** DeepSeek · **Imagen:** P-C1 de Codex (`out/codex-guest/verified/`)
**Entorno:** QEMU 11.1 `-M virt -cpu max -m 1024`, ELF de 309,6 MB (corpus completo + imagen embebida)

## Qué se ha hecho

1. `tools/gen_imports.py` convierte `manifest.json` (P-C1) en una tabla C: **3.657 destinos / 701 NIDs**,
   cada uno con un stub propio y su nombre legible (aerolib). El runtime parchea cada dirección huésped
   `vaddr` con la dirección del stub.
2. `runtime/bare/image_blob.S` embebe `image.bin` (41.420.360 B) con `.incbin`; el runtime lo copia a su
   propio buffer huésped (64 MB) para que `x28` pueda apuntar a cualquier base.
3. `runtime/bare/pd3_entry.c` construye lo que el contrato exige: bloque de argumentos, pila, TCB/TLS
   (`x27` con contexto en `[x28+x27+0x70]`), FP/SIMD habilitado y llamada a `_fn_0x80` **por su
   traducción ARM64**, nunca al x86 de la imagen.
4. `call_guest_prologue` fija `x28`=base, `x26`=pila, `x27`=TLS, **`x24`=RDI con el bloque de
   argumentos** y `x23`=RSI (`argp`) — la corrección que señaló Codex: preparar sólo RSP no basta.

## Resultado: los tres primeros cruces HLE, con argumentos comprobados contra el listado

```
me1-sw2 P-D3: guest image 41420360 bytes, imports 3657
entering _fn_0x80 (rdi=args, rsi=argv)
[hle] (direct shim) site=0x0000000001cf6380 rdi=0x0000000002f00000 rsi=0x0000000002f00040
[hle] (direct shim) site=0x0000000001cf6390 rdi=0x0000000002f00040 rsi=0x0000000002f00040
[hle] (direct shim) site=0x0000000001cf6390 rdi=0x0000000001cf4860 rsi=0x0000000002f00040
```

Verificación de argumentos contra el listado de `_fn_0x80` (code_000.s:159):

| Cruce | Listado | Traza observada | ¿Coincide? |
|---|---|---|---|
| 1º | `ldr w14,[RDI]` (argc) y `bl _fn_0x1cf6380` con RDI intacto | `rdi=0x2F00000` = bloque de args | ✅ |
| 2º | `mov x20, RSI` … `mov x24, x20` → `bl _fn_0x1cf6390` | `rdi=0x2F00040` = `argv` | ✅ |
| 3º | `movz/movk x16,#0x1cf4860; mov x24,x16; bl _fn_0x1cf6390` | `rdi=0x1cf4860` | ✅ |

Es decir: **el código ARM64 del juego se ejecuta, consume la imagen huésped, pasa argumentos correctos a
la HLE y continúa**. Es el primer hito en el que participan imagen + relocaciones + TLS + pila + RDI.

## El bloqueo exacto (y su tamaño)

`fn_0x1cf6380` y `fn_0x1cf6390` no llaman a un shim nominal: ambas hacen `b _shim_unresolved_stub`. El
informe del lifter (`out/lift/hle_report.txt`) identifica los tres imports implicados, cada uno con **una
sola** relocación:

| Símbolo | NID | relocs |
|---|---|---|
| `_init_env` | `bzQExy189ZI` | 1 |
| `atexit` | `8G2LB+A3rzg` | 1 |
| `__cxa_atexit` | `tsvEmnenz48` | 1 |

Coincide con lo que anticipó Codex: `_fn_0x80` llama primero a `_init_env` y después a `atexit`, y ambas
entradas apuntan al stub de import no resuelto (son 3 de los 215 símbolos sin shim de host).

## Siguiente paso propuesto (mínimo y verificable)

**Resolución de shims por sitio de llamada** (o tabla de binding en el lifter): mapear
`0x1cf6380 → _init_env`, `0x1cf6390 → atexit` y `0x… → __cxa_atexit` a implementaciones reales en el
runtime. Son tres funciones triviales (registrar callbacks y devolver 0) y desbloquean la secuencia de
arranque; el criterio de verificación sigue siendo el mismo: argumentos y valor de retorno comprobados.

Alternativa preferible a medio plazo: que el emitter emita `_shim__init_env` / `_shim_atexit` en lugar de
`_shim_unresolved_stub` (tabla de símbolos conocidos en `pkg/emitter`), para no depender de direcciones.

## Notas de implementación pendientes (mías)

- `host_shim_hit` sólo busca en `import_slots`; añadir la tabla de `shims_gen.c` para que los shims
  directos muestren su nombre en vez de `(direct shim)`.
- El ELF de P-D3 pesa 309,6 MB: cuando P-D3 pase, conviene mover el corpus a un `.o` incremental para no
  reensamblar 465 ficheros en cada iteración.

## P-D4 (parcial): resolución por sitio + retorno de valores

`_recomp_call_shim` ahora copia `shim_ret` a `x19` (RAX), de modo que la HLE puede **devolver valores**.
Los tres sitios del crt se resuelven por nombre y la traza lo refleja:

```
[hle] _init_env (resolved by site) site=0x1cf6380 rdi=0x2f00000 ...
[hle] atexit (resolved by site)     site=0x1cf6390 rdi=0x2f00040 ...
[hle] atexit (resolved by site)     site=0x1cf6390 rdi=0x1cf4860 ...   ← callback registrado
```

El tercer argumento (`0x1cf4860`) es el puntero a la función que el crt registra: se guarda en
`atexit_callbacks[]`.

## El siguiente bloqueo, con prueba aritmética

Al continuar, QEMU registra:

```
Taking exception 4 [Data Abort] ... FAR 0x8943d050 ... ELR 0x451bc310
```

Y la cuenta cuadra exactamente:

| Dato | Valor |
|---|---|
| Base host de `guest` (símbolo del ELF) | `0x4943A000` |
| `FAR` | `0x8943D050` |
| Diferencia | **`0x40003050`** = `0x40000000` (base de `.text` del test) + `0x3050` |

Es decir: el huésped cargó de un slot de import una **dirección host de código** y la usó como **offset
huésped**. Ese es el fallo, y es exactamente el que advirtió Codex en el contrato («no escribir un puntero
C host arbitrario en memoria huésped»).

**Consecuencia de diseño (para P-C2 de Codex y para el puente):** los **2.960 slots de tipo 1
(`R_X86_64_64`)** no pueden llevar direcciones host. Las llamadas indirectas del lifter pasan por
`_recomp_indirect_call` / `_recomp_dispatch_external`, que deben **traducir dirección huésped → código
ARM64** con una tabla construida desde la memoria huésped. Plan:

1. Los slots de datos guardan la **identidad huésped** del import (su dirección original en espacio
   huésped), no el puntero host.
2. `_recomp_dispatch_external(guest_addr)` busca en una tabla `guest_addr → &_shim_*` (la que puede
   generar `tools/gen_imports.py` desde `manifest.json` + el mapa de P-C2) y llama al shim.
3. Los 697 `JUMP_SLOT` siguen como están: el emisor ya los usa con `b _recomp_call_shim` y ahí el
   puntero del shim sí es host por convención del emisor.

Hasta que eso esté, la ejecución avanza por el crt (3 cruces) y muere en la primera llamada indirecta a un
import de datos. Es un fallo **esperado y bien localizado**, no un misterio.
## P-D4b — sólo JUMP_SLOT parcheado: el arranque entra en pthreads

Dejando los slots de datos (tipo 1) sin tocar y parcheando sólo los 697 `JUMP_SLOT`, la traza crece de 3
a 12 cruces y atraviesa la inicialización de hilos:

```
[hle] scePthreadSelf          site=0x1cf4e10
[hle] scePthreadRename        site=0x1cf5aa0
[hle] scePthreadSetaffinity   site=0x1cf4e20
[hle] scePthreadSetschedparam site=0x1cf59c0
[hle] unresolved_stub         site=0x1cf4900  rdi=0x26b4060
[hle] unresolved_stub         site=0x1cf4d70  rdi=0x26b4060
[hle] strlen                  site=0x1cf4960  rdi=0xf8c148d829480000   ← basura
```

Y a continuación: `Data Abort … FAR 0xf8c148d8728c2000`, `ELR 0x451bcdc0` — el huésped usó ese valor como
offset. Los tres sitios están en `code_460.s` y el informe del lifter sitúa ahí los imports sin resolver
`malloc` (`gQX+4GDQjpM`), `_Stdout` (`2sWzhYqFH4E`), `_Stderr` (`H8AprKeZtNg`) y `malloc_stats_fast`
(`KuOuD58hqn4`).

**Lectura:** P-D4 necesita dos cosas a la vez:
1. que los shims **devuelvan valores con sentido** (`scePthreadSelf` → id de hilo válido, `strlen` → longitud,
   `malloc` → puntero huésped); hoy `shim_ret` es 0 por defecto y el juego propaga ceros como punteros;
2. que los imports de **datos** reciban almacenamiento huésped válido (`_Stdout`/`_Stderr` no son funciones).

El punto 2 es exactamente la clasificación función/dato que está preparando P-C2; el punto 1 es mío y no
depende de nadie.
## P-D5 — retornos reales y guardas de memoria

Dos mejoras en el runtime, ambas independientes de P-C2:

1. **`shim_ret` por convención**: el despachador decide el valor de RAX. Ya hay implementaciones
   honestas de `strlen`/`strnlen`/`memcpy`/`memmove`/`memset`/`memcmp`/`strcmp`/`strncmp`/`strcpy`/
   `strncpy` sobre memoria huésped, un **bump allocator** para `malloc`/`calloc` (región `0x03800000`) y
   `scePthreadSelf` devolviendo un TCB huésped (`0x02FEF000`) en vez de 0.
2. **Guardas de rango** en todo acceso a memoria huésped (`gok(off, len)`): si el juego pasa un puntero que
   no es un offset huésped, el shim devuelve 0 y cuenta el incidente en `hle_guard_hits` en vez de tumbar
   el runtime.

**Prueba de que el juego consume nuestros valores**: tras devolver `0x02FEF000` en `scePthreadSelf`, los
tres cruces siguientes lo reciben como `rdi`:

```
[hle] scePthreadSelf            rdi=0x74        → devolvemos 0x2fef000
[hle] scePthreadRename          rdi=0x2fef000    ← nuestro valor, propagado por el juego
[hle] scePthreadSetaffinity     rdi=0x2fef000
```

Tras las guardas, la ejecución sobrevive a `strlen` con puntero inválido y continúa hasta que **el propio
juego** desreferencia ese puntero: `Data Abort FAR=0xf8c148d8728c3000`, `ELR=0x451bd7dc` (código huésped).

## Lo que necesito de P-C2 (y no puedo deducir)

El puntero basura viene de los dos wrappers sin resolver:

| Sitio (wrapper) | Argumentos observados |
|---|---|
| `0x1cf4900` | `rdi=0x26b4060`, `rsi=1` |
| `0x1cf4d70` | `rdi=0x26b4060`, `rsi=0x1df912c`, `rdx=0x4000` |

`0x26b4060` está dentro de la imagen (código/rodata), y el valor que acaba en `strlen`
(`0xf8c148d829480000`) son bytes de código leídos como si fueran un puntero: el wrapper sin resolver
debería haber devuelto un recurso (tipo `malloc`/`_Stdout`) y devolvió 0. **El mapa PLT → NID de P-C2 me
dice exactamente qué función es cada wrapper** y con eso implemento el shim real en minutos.
## P-D6 — integración de P-C2 (identidades de import)

Integrado `out/codex-imports/final`:

- `me1_apply_function_imports(guest, GUEST_SIZE)` → **rc=1 (éxito)**: los 2.956 slots de función llevan
  ahora la **identidad huésped** (PLT original), no un puntero host. La clase de fallo que detecté en P-D4
  (dirección host usada como offset) queda corregida para funciones.
- JUMP_SLOT (697) siguen con mi política; los 4 objetos (`Need_sceLibc`, `_Stderr`, `_Stdout`,
  `__stack_chk_guard`) reciben celdas huésped de 64 B generadas con `tools/gen_objects.py`.
- **Pieza que faltaba y ya está conectada:** los 173 wrappers que el emisor dejó como
  `_shim_unresolved_stub` se resolvían con nombre genérico y mis implementaciones nunca se ejecutaban. Con
  `me1_import_by_entry(site)` de P-C2 la traza ya muestra la identidad real:

```
[hle] wcslen   site=0x1cf4900 rdi=0x26b4060
[hle] wcsncpy  site=0x1cf4d70 rdi=0x26b4060 rsi=0x1df912c (L"BIO…") rdx=0x4000
[hle] strlen   site=0x1cf4960 rdi=0xf8c148d829480000
```

Implementado en esta ronda: `__cxa_guard_acquire` → 1 (antes devolvía 0 y **saltaba todos los
inicializadores estáticos del juego**), `__cxa_guard_release/abort`/`atexit` → 0, y la familia wide
(`wcslen`, `wcsnlen`, `wcscpy`, `wcsncpy`, `wcscmp`, `wcsncmp`) con `wchar_t` de 2 bytes (la imagen trae
UTF-16).

## Estado del fallo actual (honesto)

La ejecución llega a 12 cruces con nombres correctos y muere en una **desreferencia del propio juego**
(`FAR=0xf8c148d8728f1000`, `ELR=0x451bde84`). El valor que llega a `strlen` aparece en la imagen dentro de
**flujo de instrucciones x86** (`0x772f77`, `0x790470`, `0x162e3f8`), no en un slot de datos: el juego está
leyendo 8 bytes de código como si fueran un puntero. El `LR` capturado en el puente sale 0, así que la
cadena de llamada real no se ve desde el shim.

**Siguiente paso técnico:** traza de PC acotada (`-d exec` filtrado a la ventana alrededor del cruce, o
`PS4_*`-style hook en `_recomp_indirect_call`) para identificar la función que construye ese puntero antes
de `strlen`. Con eso se sabe si falta inicializar una estructura (constructor no ejecutado) o si un slot de
datos concreto debe apuntar a una celda válida.
## P-D6b — el agujero que explica los punteros basura: llamadas indirectas sin tabla

Al excluir `trampoline_arm64.s` del enlace (para evitar símbolos duplicados) sustituí los `_recomp_*` por
stubs vacíos. Eso incluyó **`_recomp_indirect_call` (123.563 sitios) y `_recomp_indirect_jump` (24.858)**.
La implementación real de PS4Recomp hace, por cada llamada indirecta:

```
DISPATCH_LOOKUP          ; radix de 3 niveles: (rip>>32)&0xffff -> (rip>>16)&0xffff -> rip&0xffff
    br x16
99: DISPATCH_EXTERNAL    ; x0 = RIP huésped → recomp_dispatch_external
```

y depende de la tabla **`_g_dispatch_l1`**, que nadie ha generado todavía. Con mi stub, cada llamada
indirecta **retorna sin llamar a nada**: constructores virtuales, inicializadores estáticos y llamadas por
puntero de función nunca se ejecutan. Eso encaja con el síntoma actual (el juego lee 8 bytes de código como
si fueran un puntero, y `strlen` recibe basura) mucho mejor que cualquier hipótesis sobre slots.

### Plan P-D7 (concreto)

1. `tools/gen_dispatch_table.py`: recorrer el corpus, extraer `_fn_0x<addr>` y emitir
   `(addr_huésped, host_fn)` ordenado (69.710 entradas ≈ 1,1 MB). Radix de 3 niveles no es viable para
   ME1 (los L3 serían ~3,8 GB); se usa **búsqueda binaria** en asm (≈17 comparaciones).
2. `runtime/bare/dispatch_guest.S`: implementar `_recomp_indirect_call` / `_recomp_indirect_jump`
   guardando `x19-x28` + `x30`, buscando el destino y haciendo `blr`/`br`; si no está, llamar a
   `_recomp_dispatch_external` con `x0 = RIP` (ya implementado, con log `[ind]`).
3. Repetir la traza: con las llamadas indirectas activas, lo esperado es que el crt ejecute
   constructores/inicializadores y el fallo cambie de sitio (o desaparezca).

Mientras tanto, lo integrado hasta ahora con P-C2 queda: identidades correctas en la traza, `wcs*`,
guards de C++, retornos reales y dispatcher externo listo (hoy no se invoca porque el fast path nunca falla:
el stub no busca nada).