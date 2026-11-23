# me1-sw2

Mass Effect **Legendary Edition** (PS4 `CUSA19500`) running natively on Switch 2 homebrew
(`ounce-devkit` + `kaiHEN`). **Goal: all three campaigns at 60 fps.**

This repository builds the *execution layer* the game needs: a PS4 loader, an x86-64 → ARM64
ahead-of-time lifter, the `libSce*` HLE modules on top of `libounce`, and a GNM → Vulkan
renderer. It is not a game port: the game's own code is translated and run.

Order of work: **ME1 first** (smallest, no DLC, self-contained), then ME2/ME3 on the same
scaffolding. The performance target and frame budget live in
[`docs/03-goal-60fps.md`](docs/03-goal-60fps.md).

The plan lives in [`PLAN_ME1_SWITCH2_V4.md`](../PLAN_ME1_SWITCH2_V4.md); the verified facts and
decisions in [`HANDOFF_PORT_MASS_EFFECT_ARM64.md`](../HANDOFF_PORT_MASS_EFFECT_ARM64.md). This file
tracks what is actually implemented.

## Status

Status as of 2026-11-23; evidence and limits are recorded in the progress table below.
This documentation branch records reviewed results from separate branches and console probes;
it does not establish integration in `master`.

| Area | Status |
|---|---|
| Hardware bring-up | F22 ran on hardware. Later combined candidate reached Press any button and Start New Career, then stalled during the video before character selection; blue/red glitches observed. Full menu and navigation remain unverified. |
| CPU translation | Partial: PF/OF v2 corpus has guarded PC links and sampled execution tests; JumpTables recovery passes the real 0xfb10/0xfe52 dispatch regression. A separate compatible runtime/corpus NRO ran on Switch. This does not establish full CPU equivalence or master integration. |
| ARM64 execution | QEMU and hardware execution demonstrated for selected paths; neither establishes full CPU equivalence. |
| Shaders and renderer | Partial: GDS A3 synthetic tests and one f952 compute copy pass on Switch within stated limits. General compute, image correctness, resource synchronization and full game graphics remain open. |
| HLE and runtime | Partial: directed runtime_thread FIXED/QUOTA probes pass 22/22 checks on Horizon; the fixture does not link the game corpus or validate complete HLE and scheduling. |
| 60 fps and campaigns | Not established. |

## What the analysis phase produced

- A PS4 **SELF reader** (`tools/ps4elf.py`): SELF header, block table, SCE dynamic table,
  string/symbol tables, import libraries, needed modules, imported NIDs.
- A **canonical ELF rebuild** (`tools/extract_self.py`): the naive "strip the SELF header" trick
  is *wrong* - a SELF stores its segments in its own block table, so the rebuilt ELF is what a
  loader can use. Verified: after rebuild, `PT_DYNAMIC` holds the SCE table exactly at its
  `p_offset`, and both files parse to identical results.
- A **NID → name → module map** (`tools/nid_map.py`): all 702 imported NIDs resolved.
- Measured surface of ME1: **108 needed modules, 57 import libraries, 702 imported NIDs
  (libc 119, GNM 67, NP 46, kernel 40, POSIX 35, net/http/ssl 64, Fios2 18, audio 28,
  VideoOut+GnmDriver 9, saves/user/system 19, Pad 5), ~380.9k RELA, 697 JUMPREL**.
  `libSceAjm` is **not** imported (no ATRAC9 path); Bink and ISACT live inside the game binary.

## Requirements

- Python 3.11+ (no third-party packages).
- Your own copy of the game, dumped legally. Game data is never committed.

## Usage

```sh
# 1. Rebuild a loadable ELF from the SELF container
python tools/extract_self.py <game>/ME1/LTCG-BioGame.elf out/ME1.canonical.elf

# 2. Read the imports (the HLE surface the runtime must implement)
python tools/ps4elf.py out/ME1.canonical.elf --nids

# 3. Machine-readable report
python tools/ps4elf.py out/ME1.canonical.elf --out out/imports_ME1.json
```

The tools also accept the original SELF directly; they locate its metadata on their own.

## Switch 2 runtime I/O probe

The first libounce/libnx platform module is built with the real ounce-devkit SDK from WSL:

```sh
source /opt/devkitpro/devkita64.sh
make -C runtime/switch
```

The resulting NRO is `dist/runtime-io.nro`. Copy it to the SD card and optionally create
`sdmc:/probe.ini` with exactly one line in this format (a trailing newline is accepted):

```text
file=<ruta>
```

`<ruta>` is relative to the SD root, for example `switch/me1/EntryMenu.xxx`; the optional
`sdmc:/` prefix is also accepted. Without `probe.ini`, the probe reads
`sdmc:/switch/runtime-io.bin`. It writes the same line-flushed diagnostic output to the
screen and `sdmc:/rtio.log`, waits for `+`, and exits after 60 seconds.


## Go loader (cross-checked against the Python tools)

`loader/` is the start of the runtime-side loader, in Go (the language of the lifter we fork
from PS4Recomp). It parses the SELF/ELF on its own and builds the guest image:

```sh
cd loader
go test ./...                                  # synthetic-SELF fixture, no game data
go run ./cmd/loadercli inspect ../out/ME1.canonical.elf
go run ./cmd/loadercli image ../out/ME1.canonical.elf --json ../out/reloc_ME1_go.json --slots ../out/slots_ME1.csv
```

Both implementations (Python and Go) are kept on purpose and must agree on the real executable:

| Metric | Python | Go |
|---|---|---|
| RELA entries | 380,893 | 380,893 |
| applied offline (R_X86_64_RELATIVE) | 377,933 | 377,933 |
| symbol-based (import slots) | 2,960 | 2,960 |
| JUMPREL slots | 697 | 697 |
| guest image | 41,420,360 B | 41,420,360 B |

**NID alphabet gotcha:** PS4 NIDs use a base64-like alphabet that includes `+` and `-`. An
`[A-Za-z0-9]` filter silently drops ~26 % of them (522 instead of **702**). Both tools now use the
correct set; the numbers in every document were corrected.
## Layout

```
tools/      ps4elf.py (reader), extract_self.py (SELF -> ELF)
docs/       analysis reports and design notes
loader/     C++ loader (planned: port of the Python reference)
runtime/    HLE modules over libounce (planned)
renderer/   GNM -> Vulkan (planned, based on shadPS4's Vulkan renderer)
app/        NRO entry point and resources (planned)
scripts/    environment checks and setup helpers
ci/         build workflows
out/        generated reports (gitignored)
```

## Legal

Only use files you dumped from a copy you own. No game files, keys or firmware are distributed
here. Upstream components keep their licenses: shadPS4 (GPL-2.0-or-later), PS4Recomp (GPL-2.0),
kaiHEN (GPL-2.0-only with exemption), libnx/libkaihen (ISC), ounce-devkit (MIT).

> Este repositorio es GPL-3.0 (ver `LICENSE`) para poder reutilizar código de shadPS4 y OpenBLOPS-NX; regla de atribución en `docs/reuse-policy.md`.

<!-- PROGRESS:BEGIN -->
## Progreso

Evidencia revisada: 2026-11-23. Base documental: `caaefc3853e74d13b527cee87c74f16885dfb788`; inventario historico `7108b615f2a54b358c7d0db2e2e8ddcf2839d846`. Los inventarios estaticos identifican candidatos, no soporte; una rama, simbolo o handler no acredita semantica. Los avances siguientes pertenecen a ramas y ensayos separados, sin declarar integracion en `master`. Procedencia y limites: [corte de evidencias](docs/translation-status-20261123.md).

| Categoria | Estado | Cobertura estatica | Pruebas | Integracion | Fuentes |
|---|---|---|---|---|---|
| Imports del sistema | parcial | Historico: 697 imports, 344 clasificados por heuristica como handler; rows.json conservado en el worktree 1bf1f275, productor no acreditado. | La clasificacion no demuestra comportamiento completo. | HLE parcial; faltan validaciones funcionales. | [auditoria de imports](tools/audit_imports.py), [revision CPU](docs/investigator-cpu-20261122-1815.md) |
| CPU x86-64 / PF y OF | parcial | Corpus ABI v2: 466 objetos; 244.949 reducciones reales de calculo de flags con liveness, no operaciones aritmeticas eliminadas. Inventario historico: 6.584.913 comentarios de instrucciones y 2 marcas UNSUPPORTED, sin identidad acreditada con F22. | PC: liveness on/off coincide con x86 en 2.816 registros por variante y rechaza negativos; enlaces con cpu_abi explicito y rechazo de mezclas. Regresion historica: 5.134 casos/274 opcodes muestreados con exclusiones; MMX: 7 casos emitidos/contexto, alcance limitado. | Runtime y corpus compatibles evaluados juntos en PC y candidato conjunto separado. Sin equivalencia CPU completa, validacion de todos los sitios ni integracion en master. | [PF/OF PC](docs/translation-status-20261123.md#pfof-pc) |
| JumpTables | parcial | 8.298 gates locales preservados; 0xfb10 conserva 705 bloques y 14 destinos de 0xfe52, incluido 0xffad. Fallback512 sin elevar. | QEMU on/off: 272 comprobaciones por variante sin diferencias; negativo sin metadata: 224 fallos. CRT supera el salto invalido anterior. | Correccion 22786c6 incluida en candidato conjunto; no valida toda la funcion, scheduler ni juego. | [JumpTables](docs/translation-status-20261123.md#jumptables) |
| Hilos y ABI | parcial | runtime_thread, contexto guest y fibras del banco dirigido libnx. | Horizon FIXED/QUOTA serializados: 22/22 cada uno, CHECK2 presente, cero NUL; cuota yields=1 returned=1. | No enlaza corpus del juego ni acredita HLE completo, preempcion o hilos ajenos a libnx. No resuelve causa de NUL historicos. | [runtime_thread](docs/translation-status-20261123.md#runtime_thread-horizon) |
| GCN y GDS | parcial | Historico: 62.283/62.483 compilados; 200 fallos. Presencia de opcode o compilacion no demuestra semantica. | Switch GDS A3: 16 casos, subgrupo32, contadores, multiconjuntos, guardas, inactivos y negativos correctos. | SPIR-V precompilado; orden lane a indice variable. No acredita traduccion ARM64, equivalencia de orden GCN ni frame; validacion Vulkan desactivada. | [GDS A3](docs/translation-status-20261123.md#gds-a3) |
| Etapas y compute f952 | parcial | Rutas VS, PS y CS; GS, ES, HS y LS sin acreditar. | Traduccion GCN en dispositivo y copia compute upstream f952: 8.355.840 bytes identicos a v4. PASS funcional; gate textual estricto FAIL por GetInstanceLayers con VK_SUCCESS y lista vacia. | Un caso compute sin imagen ni frame; validacion Vulkan desactivada. No acredita renderer general ni aplicacion de estas rutas al juego. | [compute f952](docs/translation-status-20261123.md#compute-f952) |
| PM4, texturas y vertices | parcial | Inventario de paquetes y formatos basado en casos y tablas; no acredita soporte. | Replays y bancos especificos con limites documentados. | Orden, coherencia, fast clear y validacion general en hardware pendientes. | [auditoria grafica](docs/me1-ui-review-audit.md) |
| Ejecucion del juego | parcial | Candidato separado ME1-COMBINED-a869cb44d9001109 con runtime y corpus ABI compatibles. | Usuario: Press any button y Start New Career; bloqueo en video anterior al selector, glitches azules/rojos y cierre manual. Logs: CPU_PROGRESS_ONLY, SubmitFlip1731 y meseta de 239 muestras con heartbeat vivo. | No acredita menu completo, selector, navegacion completa, frame correcto, 60 fps ni fase 1 terminada. Causa CPU/GPU/video/HLE indeterminada; SubmitFlip no prueba imagen correcta. | [juego y limites](docs/translation-status-20261123.md#juego) |

Los imports proceden de datos historicos del worktree 1bf1f275, no de una auditoria nueva; esa revision no identifica por si sola el productor. Inventarios y entradas fijados en tools/progress/inventories-20261122.json; no acreditan identidad con F22.

El porcentaje ponderado anterior dividia el peso clasificado automaticamente como implementado por el peso total: imports usaban raiz cuadrada de sitios de llamada; x86 apariciones estaticas; GCN un peso por opcode mas raices cuadradas de shaders. El 100,0 % x86 redondea 6.584.913/6.584.915 (99,99997 %): no mide correccion, frecuencia dinamica ni integracion. Los pesos entre categorias no son comparables.
<!-- PROGRESS:END -->
