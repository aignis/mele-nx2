# T50: all eleven direct I/O output paths use guest-write ownership

Base: `07d4d3e27e1e75c5f9a3a99c686c00eec924e6a6`. All eleven entries in T44's `pending-writers.json` are closed in the Switch/default implementation of `lift_hle_io.c`. The inherited ReadState/Read output uses the same mechanism. `route-coverage.json` maps every entry to exact range and test variants. No translated corpus, B1 barrier, store thunk, renderer or NRO was changed.

## Implementation and ordering

A common `IoPublication` retains one contiguous private output under IO4, then publishes it outside every runtime mutex using the normalized guest address and full written length. The FIFO from T44 is shared across all output families. Argument validation and state/sample consumption remain in their original IO4 order; invalid branches reserve and write nothing. The timestamp and data are snapshots, so no pointer into mutable IME or I/O state escapes the preparation. A provider failure still aborts before copying, and every successful token is released once.

The current source has one contiguous output per call. Multi-field outputs are aggregated before publication: event type/user ID (8 bytes), the four-user list (16), port state (32), and the full locale structure plus strings (256). They are not published as independently reserved scalar fragments. Name writes preserve the original validation of the **requested capacity** but reserve only the bytes actually written: `min(8, capacity)`, including the terminator. Native IME text reserves exactly `2 * (length + 1)`, including empty and maximum 2048-unit results (2..4098 bytes). GetResult's 16 bytes are a separate operation, not a second disjoint range in GetStatus.

Guest-input dependencies need more than output FIFO order. IME preparation waits for earlier output commits before reading/reinitializing its guest text; ordinary non-output HLE preparation also waits before reading guest inputs or exposing state. The wait drops IO4 and rechecks the completed-ticket predicate after reacquiring it. A routed call which produces no bytes waits for the publication fence captured under IO4 before returning. This prevents both a premature NO_EVENT/finished reply and Term/Init reading old text. Device audio actions still run outside all runtime locks and outside these preparation waits. Independent output snapshots can still prepare ahead and retain FIFO publication, preserving the T44 pad behavior. Setters/reset/flip observations keep their existing private-state locking.

The only direct arena write in this file is the leased memcpy in `io_publish`; `source-audit.json` records the twelve staged branches (the pad branch serves two names). All other guest-pointer uses are inputs or delegation to another backend. The snapshot is bounded by 4098 bytes and uses no per-call heap allocation. The compiler estimates 4256 bytes for the separate, non-inlined output function and 1200 bytes for its native-audio caller; these are individual frame estimates, not a whole-program/console stack high-water measurement. The large snapshot is kept out of the frequent no-output/audio function's own frame. Tickets and completion sequence do not reset while older publications may exist.

## Runtime and QEMU controls

The focused contract checks fifteen variants covering all eleven routes, exact lease address/length, complete byte content, return values, canaries, original error precedence, invalid spans with no write/reservation, event consumption, and actual name capacity validation. It covers name capacities 1/4/32, empty/small/max IME text, and all fixed structures. Host and AArch64 each pass three repetitions. The ME1_AUDIO variant also passes with the real audio core/diagnostic implementation and a device stub that asserts unlocked entry.

Concurrent controls block an earlier lease and check mixed-family FIFO, text followed by an overlapping GetResult, delayed no-output replies, and a following Term/Init reading the newly committed text. Wait observations are explicit; the controls do not rely on a timing-only sleep. Two separate one-change negatives compile the same candidate with only (a) the no-output return fence removed, or (b) the non-output preparation wait removed. Both host and AArch64 reject (a) at the early NO_EVENT return and (b) when the keyboard open sees stale initial text. Negative C sources, commands and failure logs are retained.

The original complete suite passes **402 checks, zero failures** for baseline and candidate on host and AArch64, with byte-identical stdout/stderr traces. Provider-free cooperative/CPU-only compositions pass the same 402 checks and identical traces. The full T44 regression is also repeated, including its pad sample/FIFO controls and zero/MAX failure-token controls. Its mock provider is widened to accept the newly supported I/O spans; its behavioral assertions remain unchanged. The B4 routing control passes current exclusion and rejects the old misc50 -> IO4 inversion as expected.

Three devkitA64 objects (native2 with audio/GFX, cooperative, native without audio) compile and pass the inherited forbidden-ISA/soft-TLS audit: zero hardware TPIDR_EL0 reads and zero forbidden instructions. `component-results.json` records flags and commands. This task did not rerun full-game IME, measure menu FPS, build/promote an NRO or execute Horizon/NVK.

## Real Vulkan crossing

`tests/t50_io_publication/build_vulkan.py` reuses the real T40/T37 lavapipe/video_core/VMA object graph and MemoryManager::TryWriteBacking. Candidate and negative executables share the fixture and graph; the I/O object is current source versus exact `07d4d3e2` source, built with the same ME1_AUDIO flags and real audio core/diagnostics. Each HLE executes through the actual public dispatcher.

The fixture alone relocates Env's 16 MiB arena to guest `0x0c000000`, allowing localeconv's fixed `0x0c003800` output to be tested on its real address. The same real mapping, GPU-modified buffer producer, Vulkan fill/copy and backing memcpy remain in use. Each resource is 16 KiB at `[0x0c002000,0x0c006000)`. Other outputs start at `0x0c002fff`; the maximum 4098-byte text spans three pages and remains inside the resource. Input-only scratch is explicitly mapped separately. Two full host arenas map the same physical backing inode at the same canonical guest offset, proving real alias identity rather than copying into a stand-in buffer.

For every variant, the download owns the interval first and pauses in the real backing copy. The actual HLE is observed waiting on the real lease table with zero local service-lock depth. A third OS thread takes IO4 while the writer waits, and a disjoint lease can progress. Each alias publishes once. An independent byte oracle checks the complete output and all nonoverlapping GPU-produced bytes.

**15 positives exit 0 with zero mismatching bytes. 15 actual-baseline negatives exit 42 and lose exactly their output size**, from 1 to 4098 bytes. Cases include ControllerInformation, all user outputs, both audio getters, three text/name boundaries, GetResult, and localeconv. `vulkan-results.json` and the evidence archive retain whole-buffer hashes, final/expected buffers, commands and logs. This proves the tested real buffer readback crossing, not a console performance result.

## Remaining work for composition

There are no remaining direct output paths from the eleven-entry inventory in this file. Global native2 graphics composition remains blocked: C/libc, file/read, wait-result, thread-init and renderer host/asynchronous writers outside this task are not certified. `pending-writers.json` records that distinction.

The PC-only paced/silent audio backend deliberately remains delegated to `runtime/host/lift_audio_silent.c`: its GetPortState (32 bytes) and GetLastOutputTime (8 bytes) still write under its own mutex without a lease. It has a separate port table and deadline clock; redirecting it into the Switch state machine would change its semantics. It is not the Switch ME1_AUDIO path and is used by the explicit no-graphics CPU diagnostic. Covering that backend requires its own snapshot/publication change. No global ownership certification or NRO promotion is inferred from the eleven closures. The composition guard and generator now identify the remaining external-writer inventory; historical T44 reports stay unchanged.

## Reproduction and evidence

Run sequentially in WSL without another QEMU process:

```sh
python3 -B tests/t50_io_publication/run.py NEW_UNIT_OUTPUT
python3 -B tests/t50_io_publication/build_vulkan.py NEW_VULKAN_OUTPUT
python3 -B tests/t44_pad_publication/run.py NEW_T44_OUTPUT
python3 -B tests/e1_b4/run_io.py NEW_ROUTING_OUTPUT
```

The Vulkan runner explicitly depends on the retained T40 bank `/home/icasula/e1-t40-evidence/vulkan-checked` and T37 environment/object graph. Exact link working directory, flags and SDL/XDG environment are recorded in the archived `commands.json`. Extra ME1_AUDIO, SDK and provider-free commands are in the component/native-audio result files. `evidence.tar.gz` contains full final logs, fixture sources, negative sources, result files and all final/expected buffers. Binaries stay local and are pinned by `artifact-hashes.json`; source and report hashes are independent of the eventual commit SHA.
