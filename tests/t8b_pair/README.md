# Joint E2/E3 paired-submit validation

Inputs: E2 70ce88ae33ce38541333a3ecad8fb90a3f25184b, E3 base
0f6fa8a878763d358c307ca2c648b853b20cc66d plus the two compatibility fixes below.
E2 source is exported to an ext4 snapshot, not merged into a shared branch.
No game NRO, FTP, integration/me1 change, or Vulkan execution in this delivery.

Contract contrast with E2 docs/t8b-paired-submit-contract.md:
- Indexed pairs/accumulated submits agree. E2 emits nd=nc, retaining every original
  slot including empty CCBs. Backend consumes that representation without compaction.
- Missing optional CCB arrays or non-null address with effective length0 become
  canonical {0,NULL,0} at capture. Backend accepts it. It also accepts nc=0 as a
  broader direct API convenience, but E2 never emits nc=0 alongside nonempty DCBs.
- DCB holes always reject the affected frame; nonempty CCB with absent address,
  bad sizes/ranges and limits reject before backend submission. Invalid later
  capture marks the whole staged frame bad; no earlier captured pair is submitted.
- E2 permits zero pairs after validating required GNM arrays. It intentionally
  emits null ABI arrays for that frame. E3 originally rejected this: fixed backend
  to require dcbs only when nd>0. Empty frame produces no Liverpool submit and can
  still present the registered buffer. Mandatory GNM arrays remain E2's concern.
- E2 snapshots non-word-aligned guest-address bytes via memcpy into aligned words.
  Upstream does not reject those guest addresses. Removed E3's extra guest_addr
  alignment rejection: guest_addr is metadata, while words must remain a valid
  aligned host u32 pointer. Joint and entry-point tests cover an odd guest offset.
- E2 limits16 pairs/GNM,256/frame,16MiB copied/frame,0x3ffffc bytes/span, and rejects
  non-word-aligned byte lengths (documented stricter policy than upstream shifting).
  Backend enforces per-span size and arena backing bounds, validates/copies all
  inputs before submitting, and synchronously drains each pair. E2's frame limits
  are producer admission rules, not independently duplicated backend limits.
- Backend's existing arena acceptance remains [4MiB,arena_size), unlike E2's raw
  [0,guest_size) capture bounds. This is a known T8b arena/model limitation, not
  new proof of live PS4 mapping validity. Tests that reach E3 use compatible ranges.

Executed evidence layers, deliberately distinct:
1. ORIGINAL E2 suite run.sh on frozen E2 snapshot, AArch64 Linux static/QEMU: PASS
   fast invalidation,heap invalidation,FIFO async copy,paired spans,VideoOut46/46.
   Its backend functions are E2's existing mocks. Initial full console output is
   in Relevo tool trace; e2-suite-result.json records exact command/exit/markers.
2. E3 tests/t8b_spans/run.py: PASS with ASan/UBSan on actual submit-entry body,
   fake GPU/context boundaries. Includes empty ABI frame and odd guest metadata.
3. run_joint.py: real E2 capture/staging/FIFO/worker plus actual production E3
   lift_vc_submit_gfx body, ASan/UBSan. Five other ABI calls and GPU/context are
   explicitly HOST TEST DOUBLES, not claims of real Vulkan init/present execution.
   Tests absent CCB arrays, absent length array, zero size/non-null address,
   multiple accumulated GNM submits with holes, empty frame, odd guest offset,
   invalid later DCB/CCB,17-call/257-frame/16MiB-overflow cases and no partial sends.
   Producer guest bytes are modified after capture; actual submit still sees the
   snapshots. Wrapped E2 worker free asserts all expected synchronous drains have
   completed before releasing frame allocations. ASan detects lifetime errors.
4. build_real_bank.py: actual ARM64 E2 bridge/render-job objects linked with actual
   libshadps4_videocore_sw2.a and SDK, with all six real ABI exports retained.
   No test doubles in this link; nm -u empty. This is a LINK-ONLY bank, not an
   executed GPU test. Main roots the functions; no synthetic GPU work is executed.
   All six real backend functions have NOT been dynamically exercised together.

Reproduce (PowerShell for snapshot, then WSL; no /tmp or shared checkout):
python tests/t8b_pair/prepare.py
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_pair/run_e2.py
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_spans/run.py
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_pair/run_joint.py
# Package the updated library using existing t8b_build_library.py after preserving
# its previous output directory; then t8b_inventory.py and t8b_export.py.
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_pair/build_real_bank.py
Original E2 runner refuses a busy qemu-aarch64-st bank; do not bypass that guard.

Final archive:259,749,136 bytes
SHA25688420791f9062e2a9eabcd98a17043864a950f38300aa3fdff09aee178f59c5a
V:\masseffect\me1-sw2\out\wt-e3-t8-videocore\dist\libshadps4_videocore_sw2.a
Real joint link ELF SHA256ceafdc38570064d5bdb5cfd4f4f12656a1ad65508aba612ce37fcb0e9d7d7610
Evidence: ~/e3-t8b-pair-20261123/{input.json,e2-suite-result.json,joint,real-bank};
~/e3-t8b-spans-tests-20261123 for E3 suite. Exported under out/e3-t8b-pair-20261123.
Accepted standalone NRO is hash-checked unchanged by library packaging.

Guest resources NOT protected by this command lifetime proof:
- Nested/indirect command buffers referenced by PM4 addresses; only top DCB/CCB
  payloads are snapshotted. CopyCmdBuffers does not pin an arbitrary guest graph.
- Shader bytecode, inline-data backing outside copied commands, SRT pointer chains,
  descriptors/constant buffers, vertex/index/instance buffers, textures, depth/RT,
  CMASK/FMASK/HTILE, DMA sources/destinations, labels/fences/query/semaphore memory.
- Arena allocation and all referenced subranges must survive from capture through
  processing/GPU completion. Caller may not free/reuse/mutate them merely because
  bridge_submit returned: it returns after enqueueing, before renderer consumption.
- Explicit invalidate drains the CURRENT backend work, not frames still waiting
  in E2's FIFO. It is not a pin, snapshot, completion ticket, or protection against
  CPU writes/unmaps/frees before a queued frame is consumed. CPU writes are not
  serialized by backend's API mutex, and mapping lifetime is not represented here.
- Registration attributes/addresses are copied as metadata; their image backing
  is not owned. Entire guest arena must outlive bridge_stop (worker joined and
  backend shutdown completed). Runtime teardown must respect that ordering.

Therefore pairing/CPU command ownership and real-library LINKAGE are established;
complete live-game resource lifetime/coherence and execution through all six real
Vulkan functions are NOT established. Resolve pinning/snapshot/fence ownership and
perform an authorized hardware/real GPU test before interpreting this as a live
renderer acceptance gate. No success stubs were added to production to claim it.
