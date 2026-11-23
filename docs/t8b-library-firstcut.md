# T8b static library: first link checkpoint

This is a compile/link deliverable, not a validated live game renderer. No game
NRO was linked, no GPU work executed, no FTP performed and integration/me1 was
untouched. The accepted T8a standalone NRO remains byte-identical (SHA256 below).

Artifact:
V:\masseffect\me1-sw2\out\wt-e3-t8-videocore\dist\libshadps4_videocore_sw2.a
259,728,166 bytes
SHA256426f9765a68cbbd60120febeccc44026f9325306b2336c768df0222c80046ca0
Original ext4: ~/e3-t8b-library-20261123/libshadps4_videocore_sw2.a

Archive composition: all117 validated ARM64 f952 video_core/shader_recompiler/
sirit objects, the existing platform/IO/lock/number conversions and21 auxiliary
objects, actual glslang/default-resource-limit members, and the new backend.
Standalone main.o and applet/heap overrides are absent. No newly invented success
stubs. The preexisting platform boundary retains the T8a fixed non-Neo ME1 model,
explicit-disabled PageManager traps and RenderDoc logging, not guest-OS services.

Six ABI symbols are real T definitions: lift_vc_init, lift_vc_register_buffers,
lift_vc_submit_gfx, lift_vc_present, lift_vc_invalidate_memory, lift_vc_shutdown.
init binds caller arena/window, initializes real Vulkan/Liverpool objects and
submits/drains InitSequence350 once. Registration stores VideoOut descriptors;
present resolves the registered address/attributes through TextureCache. Submit
copies caller-owned command words, preserves ordering and waits for consumption.
A single API mutex serializes registration, submit, present, invalidation and
shutdown; this initial implementation is synchronous behind E2's external FIFO.
Invalidation drains GPU work before invalidating cache entries. Shutdown drains,
waits for device idle, tears down resources, flushes and fsyncs the log; no _exit.
These behaviors are IMPLEMENTED AND COMPILED, NOT exercised on hardware/QEMU.

Bank: ~/e3-t8b-library-20261123/abi-link-bank.elf. Typed volatile references retain
all six exports without invoking any. Linked against --whole-archive plus SDK
libraries, then nm -u is empty. No placeholder implementations in the bank.
Archive inventory:32,959 defined external names;312 names remain external to the
archive (C/C++ runtime, OS/libnx and Vulkan dependencies). They resolve in the bank.
Exact defined/member-undefined/residual lists are exported with the evidence;
member undefined references alone are NOT a count of unresolved archive closure.

First packaging attempt included three glslang compatibility archives consisting
only of stub.o; whole-archive exposed duplicate stub_library_function symbols.
The successful second packaging excludes exactly archives whose ar t output is
only stub.o (SPIRV,MachineIndependent,GenericCodeGen). No upstream source patched.
First attempt retained at ~/e3-t8b-library-link-attempt1-20261123.

Reproduce under WSL Ubuntu in ext4 (build consumes existing validated objects and
refuses stale hashes; it does not rebuild or change the accepted standalone):
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/scripts/t8b_build_library.py
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/scripts/t8b_inventory.py
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/scripts/t8b_export.py
Existing output archives are not overwritten: preserve/version the directory
before rerunning packaging. Original source revision f952ac205b8b31f52e47c37a15e0b22b9558f2aa;
ABI copied from E2 74fafc6096b9fe0b304e1869709409d149c2f727. Flags use devkitA64
GCC15.2,cortex-a78c+crypto,libounce Switch2,__SWITCH__ and __SWITCH2__, as captured
in summary.json and commands.json. Dependency/submodule revisions, object and
library hashes, compiler version, original compile/configure commands and flags
are recorded there. Archive creation uses deterministic ar/ranlib (-D), flattening
library members via MRI ADDLIB rather than nesting .a files.

Evidence:
V:\masseffect\me1-sw2\out\e3-t8b-library-20261123\summary.json
Same directory: commands.json, defined-symbols.log, undefined-member-symbols.log,
archive-pending-symbols.json, bank-undefined.log(empty),link-bank.log.
All commands in this first cut returned0 after the documented packaging correction.

Limits to resolve BEFORE live game integration:
- E2 capture_list independently removes empty DCB/CCB entries. The six-symbol ABI
  has no original submit index, so unequal compacted counts cannot be paired safely.
  Backend rejects nonzero unequal CCB count rather than guessing or dropping work.
  Equal counts still do not prove original index association when holes differ.
  Pairing/index-preservation needs a contract review with E2 before claiming a
  general multi-submit CE/DE backend. No E2 source changed in this delivery.
- Arena must be64KiB aligned/sized and <=4GiB. Initial map models allocated backing
  from4MiB to arena end, NOT guest virtual-mapping validity or CPU access policy.
  The six-symbol ABI cannot report mapping lifetime; unmap invalidation cannot
  remove mappings from this model. Sparse/unmapped/live-write semantics unproven.
- API serialization is conservative; caller guest-memory writes are not locked by
  this API mutex. CPU/GPU coherence, callback reentrancy and throughput need runtime
  review and tests. External FIFO lifetime/closure obligations remain at E2.
- Fixed ME1 metadata from T5 and the T8a platform provider remain; a future runtime
  must resolve ownership of metadata, logs, clocks and single Vulkan device. Do not
  link a competing legacy renderer silently. No pipeline-cache/runtime acceptance.

Accepted standalone preserved before/after:
~/e3-t8-videocore-20261123/nro/me1-t8-videocore-replay.nro
SHA256eb31624024471fb87f42b947194be419326d8f20df44e51b241ba560948fbc0f
Its separate dist copy was not touched. No archive/ELF/NRO binaries are in git.
