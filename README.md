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

Status as of 2026-11-22; evidence and limits are recorded in the progress table below.

| Area | Status |
|---|---|
| Hardware bring-up | Switch candidate F22 ran on hardware; visuals and performance remain incomplete. |
| CPU translation | Partial: sampled differential tests pass within their stated scope. CPU fixes, MMX and code_012 still need full linkage and execution; F22 predates them. |
| ARM64 execution | QEMU and hardware execution demonstrated for selected paths; neither establishes full CPU equivalence. |
| Shaders and renderer | Partial: compilation, replay and pipeline tests cover specific corpora; correct general compute, resource synchronization and graphics on Switch remain open. |
| HLE and runtime | Partial: imports and selected paths have been tested; functional completeness remains open. |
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

Evidencia revisada: 2026-11-22; revision de inventario `7108b615f2a54b358c7d0db2e2e8ddcf2839d846`. Los inventarios estaticos identifican candidatos, no soporte; una rama, simbolo o handler no acredita semantica.

| Categoria | Estado | Cobertura estatica | Pruebas | Integracion | Fuentes |
|---|---|---|---|---|---|
| Imports del sistema | parcial | Historico: 697 imports, 344 clasificados por heuristica como handler; rows.json conservado en el worktree 1bf1f275, productor no acreditado. | La clasificacion no demuestra comportamiento completo. | HLE parcial; faltan validaciones funcionales. | [tools/audit_imports.py](tools/audit_imports.py), [docs/investigator-cpu-20261122-1815.md](docs/investigator-cpu-20261122-1815.md) |
| CPU x86-64 | parcial | Corpus historico fijado: 6.584.913 comentarios de instrucciones y 2 marcas UNSUPPORTED; no se acredita identidad exacta con F22. | 5.134 casos y 274 opcodes muestreados, con exclusiones; MMX .8h validado en 7 casos de bloques emitidos y contexto guest, alcance limitado. | Correcciones CPU, MMX y code_012 pendientes de enlace y ejecucion conjunta; F22 conserva codigo anterior. | [docs/investigator-cpu-20261122-1815.md](docs/investigator-cpu-20261122-1815.md), [docs/cpu-policy-results.json](docs/cpu-policy-results.json) |
| GCN y shaders | parcial | Corpus historico: 62.283 de 62.483 compilados (99,68 %); 200 fallos. Presencia de opcode no demuestra semantica. | Compilar no acredita ejecucion ni imagen correcta; existen bancos y capturas con alcance limitado. | Seleccion, cobertura y ejecucion general en consola pendientes. | [docs/shader_audit.md](docs/shader_audit.md), [docs/me1-ui-review-audit.md](docs/me1-ui-review-audit.md) |
| Etapas de shader | parcial | Rutas de traduccion VS, PS y CS; GS, ES, HS y LS sin acreditar. | Ejecucion de casos concretos; no equivale a cobertura general. | Compute general, recursos y dependencias GPU siguen parciales. | [docs/me1-ui-review-audit.md](docs/me1-ui-review-audit.md) |
| PM4, texturas y vertices | parcial | Inventario de paquetes y formatos basado en casos y tablas; no acredita soporte. | Replays y bancos especificos con limites documentados. | Orden, sincronizacion y validacion general en hardware pendientes. | [docs/me1-ui-review-audit.md](docs/me1-ui-review-audit.md) |

Los imports proceden de datos historicos del worktree 1bf1f275, no de una auditoria nueva; esa revision no identifica por si sola el productor. Inventarios y entradas fijados en tools/progress/inventories-20261122.json; no acreditan identidad con F22.

El porcentaje ponderado anterior dividia el peso clasificado automaticamente como implementado por el peso total: imports usaban raiz cuadrada de sitios de llamada; x86 apariciones estaticas; GCN un peso por opcode mas raices cuadradas de shaders. El 100,0 % x86 redondea 6.584.913/6.584.915 (99,99997 %): no mide correccion, frecuencia dinamica ni integracion. Los pesos entre categorias no son comparables.
<!-- PROGRESS:END -->
