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

| Phase | Scope | Status |
|---|---|---|
| E0 | Devkit + Vulkan on hardware | Switch 2 builds execute on console; see the build record below |
| E1 | Reference build in shadPS4 on Windows (does ME1 boot at all?) | not started |
| **E2** | **PS4 binary analysis + lifter coverage** | **done**: 99,61 % of ME1 liftable ([`docs/05`](docs/05-e2-coverage.md)) |
| **ARM64** | **first ARM64 execution off-console (QEMU)** | **done** ([`docs/06`](docs/06-arm64-bringup.md)) |
| E3 | OunceVK capability probe | not started |
| E4–E8 | Renderer, host layer, bring-up, 60 fps tuning | not started |

## Switch 2 build record (25 November 2026)

The **09 remains the console-validated baseline**. Builds 11-19 retain it for comparison;
none of the checks below establishes sustained 30?60 FPS in the menu. QEMU exercises the
AArch64 guest CPU/HLE with a video-core mock, not Horizon or the Switch Vulkan renderer.

| Build / NRO filename | Size (bytes) | Exact SHA-256 |
|---|---:|---|
| `11-ME1-09-six-core-t100.nro` | 181,997,624 | `52169a0fb98de9b5089e877fbd541d630086c01d8e0028baac339cb6e6911794` |
| `12-ME1-09-t106-graphics.nro` | 179,621,944 | `3ccae3b08a2850a8164bbcf47d81492d74b592d41b9da36c38f4dad98066e595` |
| `13-ME1-09-multicore-graphics.nro` | 181,997,624 | `bcccd49c8213209b66ed5cd8c507f7f97d41c60673b47658b6a127ea7821cda5` |
| `14-ME1-13-run-logs.nro` | 182,009,912 | `edeb8931ea1c704e7638f4e7c4c7cde94c4f7a1fe7aa47db218c2dfb1abe05c8` |
| `15-ME1-14-boot-trace.nro` | 182,014,008 | `d9d5a62ff0b561df85917b7781e96f2a7d799c13442d42007458dab7975a3b8b` |
| `16-ME1-15-session-fd.nro` | 182,014,008 | `b1baa01181364fa665bc8ce8f31f12856c3d2b1df9a3c7e3d5e3d04420cc01e9` |
| `17-ME1-16-scratch-diagnostic.nro` | 182,018,104 | `d2e33733248c4351277a0b23c16b36eb11f4971bdebc9089522da42c5b14a9e8` |
| `18-ME1-17-cache-diagnostics.nro` | 182,022,200 | `650ce4e2c9af894a7b19601f97c4d9c336e855d7296ba90a29731d6d8c7946c4` |
| `19-ME1-18-buffer-memory-reference.nro` | 182,026,296 | `ab1a6b0547990adbb3fc26eeaa1289d21c95e9b3be84e313b91effac7ec9b8d2` |
| `20-ME1-19-prealloc-drain.nro` | 182,026,296 | `7212867f5942342e8380b5fcb9b2ffd9c6132f5199eac74dafa21deb1b345c92` |
| `21-ME1-19-adaptive-growth.nro` | 182,026,296 | `1cd18f2857b6577c77a63bb3f5341c3bd2ee90dd670e47686cd2af055247f9ce` |

**11 ? multicore on 09.** Four guest CPU preferences, graphics/submission on core 4 and
services on core 5, subject to Horizon's effective CPU mask. Includes B1, B2/B3, B4 and B6;
writer-generation pause and ASC changes are excluded. Exact-ELF ABI, `check_nro` and ISA
checks passed ([manifest](https://github.com/aignis/mele-nx2/blob/923b40dba96409388554f0b433384ab16f4ff7a2/tests/t101_multicore/evidence/delivery.json)).
The frozen multicore source candidate subsequently passed five QEMU seeds
([bank](https://github.com/aignis/mele-nx2/blob/f5382bcce45285c837d20de9eb6da70a001bc75f/tests/t126_candidate/evidence/five-seeds/summary.json));
the earlier debugger-capture failures remain recorded. FTP readback matched the exact NRO.
Console logs recovered in T147 identify build `2a985f129bfc40ca91b4aeb69b35dd3a`, run
`b8ebd4212a9ec42d029d005601c930a1`, with 168 attributed records and active frame telemetry.
This confirms execution, not a sustained menu-speed improvement or a completed playthrough.

**12 ? graphics on 09.** General texture/buffer lifetime, integer sampling, bitfield and
LDS-barrier fixes, with matching shader-cache identity. The final artifact passed
`check_nro`, ISA and object provenance checks; its CPU/runtime gate reached IME in
502.22 seconds with 3,162 flips and no recorded crashes. Full PC before/after images are
preserved in the [delivery evidence](https://github.com/aignis/mele-nx2/blob/f5e12abc7eff12d49e448d872f2f0caa66a77944/tests/t118_graphics/evidence/delivery.json).
FTP readback matched. Console startup is identified by build
`b51e38c4ca3d4787a4348a334ec35af6`, run `c5920b3f2e579fa130326e1e7a9d9060`;
only three attributed audio records were recovered. They do not validate console graphical
correctness; visual confirmation remains pending.

**13 ? combined multicore and graphics.** Composes the 12 graphics with the frozen
multicore sources. Exact-ELF ABI, B1?B6, `check_nro` and ISA passed
([manifest](https://github.com/aignis/mele-nx2/blob/a3e8d2f2312b851d64322d2a1edbcff89c2c708f/tests/t135_combined/evidence/delivery.json)).
The first QEMU attempt failed because the host retained a stale GNM-generator snapshot;
the original failure is preserved alongside the
[diagnosis and correction](https://github.com/aignis/mele-nx2/blob/43f21b75f9f2ec6e4b376e8a658d084bb126a3fe/tests/t139_abort/evidence/result.json).
The corrected resumed bank produced PASS results for 101, 202, 303 and 404; 505 was
cancelled by instruction to release the bank for logging diagnostics, so **there is no
completed 5/5 result for the combined candidate**
([preserved results](https://github.com/aignis/mele-nx2/tree/4f8810a9/tests/t153_bank_handover/evidence/preserved-t141)).
FTP readback matched. Console logs identify build `e694f80d95eb48859913e83665d162f9`,
run `db88d2dc622e6deb19da81c8014ae6a7`, with 276 attributed records. Legacy shared fatal/OOM
files lack reliable run attribution; they cannot establish which build or run caused an
allocation failure. No stable-performance or successful-playthrough claim is made.

**14 ? diagnostic logging on 13.** Build `943ca22f7f504607b396adb9fb83db24` preserves the
13 multicore/graphics composition and adds logging source `2c5b7b8b`. Each startup reserves
a fresh `sdmc:/me1/runs/<build>/<run>/` directory, including emergency, Vulkan and OOM
records. Raw Vulkan failures are persisted before the optional OOM dump or assertion.
`check_nro` passed on the NRO and matching ELF; ISA found zero prohibited instructions
and 25 inherited observations matching 13. `t149_check_run_logs.py` passed on the final ELF.
E1's sealed native/AArch64 fixture tests were reused after checking byte-identical session,
I/O and routing sources: two starts of the same binary created separate directories and
preserved the first; fatal-path persistence also passed with logging locks held.
These are short fixture checks, not two Horizon boots of the final NRO. No new five-seed
bank or route to Shepard was requested for this diagnostic build.
[Exact delivery and verification evidence](https://github.com/aignis/mele-nx2/blob/8dbc089624657e20981378eec144045727ed0883/tests/t154_nro14/evidence/delivery.json).
**FTP verified (T156):** uploaded to `/switch/14-ME1-13-run-logs.nro` on
25 November 2026 at 19:41:22 UTC; complete readback matched all 182,009,912 bytes and
the exact SHA-256 listed above. Existing builds were preserved.
**Physical console test:** returns to the menu after approximately one second, with no
visible warning. The cause remains undiagnosed. Collection and analysis of the per-run
records are pending (T157/T158); menu correctness/performance is not validated.
The 13 and validated 09 remain available.

**15 - startup diagnosis on 14.** Reproduces build 14 with `3933e8b2` and rebuilds
`runtime_lift.c`, `lift_nro_io.c` and `lift_session.c`. Startup breadcrumbs bypass the
normal logger and trace entry, entropy/reservation, formatting, `atexit`, open, write,
`fsync`, close and durable `RUN_BEGIN`; failures also leave markers in the reserved run
directory. This adds evidence for the immediate return seen with 14; it does not establish
or fix its cause. Final NRO/ELF `check_nro`, ISA (zero prohibited instructions; 25 inherited
observations matching 14), and the three objects' final-map/symbol checks passed.
T160's brief production-entry fixture is reused with matching production sources:
two normal starts and seven individually injected failures passed. Its platform/filesystem
seams are Linux fixtures. No five-seed bank was run.
**FTP verified (T162):** complete readback of `/switch/15-ME1-14-boot-trace.nro` on
25 November 2026 at 20:04:46 UTC matched all 182,014,008 bytes and the exact SHA-256
listed above; build 14 was preserved.
**Physical Switch 2 test:** closes immediately on opening, with no visible warning.
Successful Horizon startup is not validated. T166 recovered two physical sessions of
build `169179d1a16e4ef8a3e13311eaf4d972`: `begin.open` returned `-1`, `errno=5` (EIO),
when opening `session.partial` for the second time while its reserved writable descriptor
was still live. Reservation then failed before durable `RUN_BEGIN`. The same sequence
was reproduced by rejecting the second writable open in the entry fixture.
[Physical records and reproduction](https://github.com/aignis/mele-nx2/blob/248ba5e3d2a3557c9df633807acad4681c277743/tests/t166_boot/evidence/physical-result.json).
[Exact delivery and verification evidence](https://github.com/aignis/mele-nx2/blob/b2ae3ab3731369c84c0ae6b2fc5c09a06f5e3e91/tests/t161_nro15/evidence/delivery.json).

**16 - reuse the reserved session descriptor.** Reproduces the 15 composition
(`b2ae3ab3`) with `248ba5e3`. `lift_session.c` writes and synchronizes `RUN_BEGIN` and
`RUN_END` through the already reserved `session.partial` descriptor, retaining it for
subsequent session marks instead of reopening the file. The failure path clears the
reserved path. The renderer and multicore configuration remain those of 15.
The rebuilt `lift_session.o` is selected in the final map and its startup symbols are
present in the final ELF. `check_nro` passed on NRO/ELF; ISA found zero prohibited
instructions and the 25 inherited observations matching 15. The corrected T166 entry
fixture passes two normal starts and five injected failures; its production session
source matches this build. No five-seed bank was run.
**FTP verified (T170):** complete readback of `/switch/16-ME1-15-session-fd.nro` on
25 November 2026 at 20:18:44 UTC matched all 182,014,008 bytes and the exact SHA-256
listed above; build 15 was preserved.
**Physical Switch 2 test (user report):** startup succeeds and the game crashes after
the title card. The cause and the exact last image displayed remain undetermined;
session-log retrieval and diagnosis are in progress. This does not validate sustained
menu performance or gameplay stability.
[Exact delivery and verification evidence](https://github.com/aignis/mele-nx2/blob/83d4c0bb8ac8f9fe32bec712d18d2b588a9f8009/tests/t169_nro16/evidence/delivery.json).

**17 - scratch-allocation failure diagnostics on 16.** Reproduces the exact 16
composition (`83d4c0bb`) with `f0ca4ba9`. The final overlay instruments
`TileManager::GetScratchBuffer` immediately after `vmaCreateBuffer` and before its assert.
On failure it persists the actual result, requested size, buffer usage/flags, VMA memory
usage/allocation flags, required/preferred flags, requested memory-type bits and pool
presence through the session emergency descriptors. Selected memory type is unavailable;
these are request fields. This path performs no VMA queries or optional OOM logging.
`tile_manager.cpp` and `lift_session.o` were rebuilt with the generated include.
Final NRO/ELF `check_nro`, ISA (zero prohibited instructions; 25 inherited observations),
and the final ELF call from `GetScratchBuffer` to `lift_session_buffer_failure` passed.
The other 184 renderer archive members are unchanged from 16. E1's exact-method native
and AArch64 fixtures are reused after matching generated output and session sources;
each passes one success and two failure cases. No five-seed bank was run.
This is diagnostic instrumentation, not an allocation fix. **FTP verification and physical
Horizon validation are pending**, including capture of the failing allocation's actual
result and request from the console session.
[Exact delivery and verification evidence](https://github.com/aignis/mele-nx2/blob/0c1db3e587d2f3750b7008c31e803dd4279629a0/tests/t178_nro17/evidence/delivery.json).

**18 - cache diagnostics on 17.** Uses the exact 17 composition (`0c1db3e5`) with
E3's cache change `86aa287d`. Cache reads distinguish hits, absent files, identity mismatch,
invalid size and I/O errors; read/write counters expose reuse and failed persistence.
Warm-up remains serial and reports its host elapsed time. `T171_GPU_TIMING` reports
queue timestamp capability and period; it is not a measured GPU duration or an FPS result.
The cache identity is regenerated and its four consumers (`backend`, `cache_storage`,
`vk_pipeline_cache`, `vk_pipeline_serialization`) are rebuilt, retaining the 17 Vulkan
failure overlay. Other 181 renderer archive members, including the instrumented scratch
allocator, are unchanged. The final ELF retains the call from `GetScratchBuffer` to
`lift_session_buffer_failure` and contains the new cache/warm-up/timestamp records.
`check_nro`, ISA (zero prohibited instructions; 25 inherited observations) and both
link checks passed. The negative cache I/O test passed for absent files, identity/size/I/O
errors and failed writes while preserving a valid cache. No five-seed bank was run.
**FTP verified (T184):** `/switch/18-ME1-17-cache-diagnostics.nro`, 182,022,200 bytes,
matched the exact SHA-256 listed above on 25 November 2026 at 21:16:05 UTC.
**Physical Switch 2 tests (user observations):** the first two both showed the ship at
20-30 FPS and the menu at approximately 7 FPS. The second initially had visual glitches
and audio crackling/popping. After confirming difficulty, the game crashed after
approximately 15 seconds on the "Loading" screen.
A third test passed "Loading", reached Shepard at the window, showed the title card,
and crashed at the end of the logo-and-planet animation. This is a later failure point
than the earlier closure during "Loading". Recovered logs identify this third run as
`bb666e34b5925b08dbd5c433e5d8f720` (build `371455b280fb4659b557c2c3e519b23d`).
Its immediate failure is recorded: `vmaCreateBuffer` returned `-2`
(`VK_ERROR_OUT_OF_DEVICE_MEMORY`) for a **51,773,440-byte** buffer request, followed by
`upstream_assert` and `abort`. Why that allocation failed remains under investigation;
the result alone does not establish total physical-memory exhaustion. The cause of the
earlier crash during "Loading" remains **unknown**. Console cache reuse is not established.
[Exact delivery and verification evidence](https://github.com/aignis/mele-nx2/blob/141739c485f29545261988d3dfaafb9ce1d4dd9c/tests/t180_nro18/evidence/delivery.json).

**19 - buffer-memory measurement reference on 18.** Uses the exact 18 composition
(`141739c4`) with `a2419784` and `scripts/t196_build_library.py`. Three renderer units
are rebuilt; allocation, overlap/merge, lifetime, synchronization and GC policies are
unchanged. The per-run `t8-buffer.log` records original/aligned/union/final buffer ranges,
stream-leap expansion, overlaps, active/pending/destroyed bytes, CPU and cached GPU
retirement ticks, and intercepted `vkAllocateMemory` size/type/result. A failed VMA
request also records whether the driver allocation was called and the process-memory
query results. Counters exclude shutdown teardown; cached GPU ticks are not new waits.
Final NRO/ELF `check_nro`, ISA (zero prohibited instructions; 25 inherited observations)
and fusion/allocation instrumentation link checks passed. The scratch-failure diagnostic
from 17 and cache diagnostics from 18 remain linked. The native extracted-production
fixture passed normal/stream-leap ranges, lifetime counters, driver OOM/no-driver-call
cases and trace persistence across abort; platform/driver values there are simulated.
No five-seed bank was run. **This candidate measures memory; preventive GC remains
experimental and is not enabled by this change.**
**FTP verified (T201):** complete readback of `/switch/19-ME1-18-buffer-memory-reference.nro`
on 25 November 2026 at 22:17:47 UTC matched all 182,026,296 bytes and the exact SHA-256
listed above; build 18 was preserved.
**Physical Switch 2 test (user report):** the logo-and-planet animation finished, then
the game closed before the in-engine cinematic. T204 recovered run
`2f3d92a0459e653b767b1142010812a0` (build `925f1b55c37b45eb9f3afded4ebe4031`).
Request `24135` failed for **12,271,616 bytes**: all three intercepted `vkAllocateMemory`
attempts and the enclosing VMA request returned `VkResult=-2`
(`VK_ERROR_OUT_OF_DEVICE_MEMORY`), followed by assert/abort. At that failure the process
memory query reported **4,030,464 bytes available**, while the buffer trace counted
**344,539,136 pending bytes**. These are process availability and tracked pending-buffer
bytes, respectively. No explicit fusion/merge event was recorded; the range record is
not proof of a completed fusion for this failed request. The logs do not establish what
portion of the pending bytes was safe to reclaim, or that preventive GC would avoid the
failure; that remains under investigation.
[Exact delivery and verification evidence](https://github.com/aignis/mele-nx2/blob/313d3753c09c6774435b426213eb1847ab08fcd0/tests/t200_nro19/evidence/delivery.json).

**20 - completed-retirement drain experiment on 19.** Composes exact 19 (`313d3753`)
with `de00422e` using `scripts/t198_build_library.py`. Before buffer-overlap resolution
and reservation, it drains completed scheduler operations without waiting for unfinished
GPU work or evicting active resources. Callback execution is guarded against recursive
queue draining. VMA callbacks and the wrapped `vkFreeMemory` distinguish tracked live,
peak and actually returned bytes; `t8-buffer.log` adds per-reservation drain records.
The 19 range/allocation/lifetime diagnostics, 18 cache diagnostics and 17 scratch-failure
instrumentation remain linked. Final NRO/ELF `check_nro`, ISA (zero prohibited instructions;
25 inherited observations), instrumented calls and drain-before-reservation checks passed.
Six native Vulkan fixture cases passed budget, copy/reuse, completed versus unfinished
retirements, callback recursion and actual free-return accounting. These are native
fixtures, not a guest playthrough or a console memory/performance measurement.
No seed bank was requested. **FTP and physical Switch 2 testing are pending.** Whether
this avoids the 19 failure remains unverified; the 19 artifact is preserved.
[Exact delivery and verification evidence](https://github.com/aignis/mele-nx2/blob/d634fc541d4e2522786223d09977d10619a70ecd/tests/t198_nro20/evidence/delivery.json).

**21 - adaptive anticipatory buffer growth on 19.** Composes exact 19 (`313d3753`)
with `1b67e884` using `scripts/t209_build_library.py`. This is independent of 20:
no T198 preallocation drain or active-resource eviction is included. When VMA's
committed block bytes plus the incoming request reach the renderer's existing
critical-memory threshold, optional left/right stream-leap growth is suppressed.
Below that pressure threshold the existing growth policy remains unchanged.
Required connected buffer capacity is retained; existing buffers are not shrunk.
The 19 allocation/range/lifetime telemetry remains enabled and adds required-range,
anticipatory-byte and pressure-policy fields. Only two renderer archive members
change from exact 19; the scheduler and Vulkan instance members are unchanged.
Final NRO/ELF `check_nro`, ISA (zero prohibited instructions; 25 inherited observations),
adaptive-policy linkage, inherited diagnostics and absence of T198 checks passed.

The native Vulkan/VMA fixture passed six directed cases, both policies, three
repetitions each, plus cross-TU trace persistence after controlled abort. On the
160-step revisit sequence, peak tracked bytes fell from **86,704,128 to 23,298,048**
and copied bytes from **489,816,064 to 211,304,448**. The cost of revisiting addresses
was **82 to 161 reservations** and **81 to 160 fusions**: less anticipatory capacity
can require more allocations and merges. Fixture medians were 304,046 versus
114,486 microseconds, including validation; these are PC test timings, not console
menu FPS. Under a constrained 64 MiB fixture budget the reference failed at step 46,
while the adaptive sequence completed all 160 steps. Contents were checked, and
low-pressure structural counters were unchanged. These directed sequences do not
establish that the console failure of 19 is avoided.
**No seed bank requested. FTP and physical Switch 2 testing are pending.** Build 19
remains the memory control; 20 and 21 exercise separate mechanisms.
[Exact delivery and verification evidence](https://github.com/aignis/mele-nx2/blob/3165728432a58d1f08f61c84f7422d278f194ce0/tests/t219_nro21/evidence/delivery.json).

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

Generado por `python tools/progress/render.py` (datos de `tools/progress/collect_*.py`). Peso: imports = raíz cuadrada de los sitios de llamada, x86 = apariciones del mnemónico, GCN = 1 por opcode. Colores: verde implementado, azul sin verificar, amarillo parcial, naranja stub, gris ausente.

| Categoría | Implementado (por peso) | Elementos | Mapa |
|---|---|---|---|
| Imports del sistema | 77.9% | 344/697 | [docs/progress/imports.svg](docs/progress/imports.svg) |
| Instrucciones x86-64 liftadas | 100.0% | 329/330 | [docs/progress/x86.svg](docs/progress/x86.svg) |
| Opcodes GCN (shaders) | 67.1% | 540/933 | [docs/progress/gcn.svg](docs/progress/gcn.svg) |
| Etapas de shader | 42.9% | 3/7 | [docs/progress/stages.svg](docs/progress/stages.svg) |
| PM4, texturas y vértices (replay) | 37.5% | 33/88 | [docs/progress/gfx.svg](docs/progress/gfx.svg) |

Shaders del juego traducidos (compilar-solo, `docs/shader_audit.md`): 62283/62483 (99.68%). En la categoría GCN los elementos de shaders pesan raíz cuadrada del recuento.

![Imports del sistema](docs/progress/imports.svg)
![Instrucciones x86-64 liftadas](docs/progress/x86.svg)
![Opcodes GCN (shaders)](docs/progress/gcn.svg)
![Etapas de shader](docs/progress/stages.svg)
![PM4, texturas y vértices (replay)](docs/progress/gfx.svg)
<!-- PROGRESS:END -->
