# T37: real Vulkan readback versus guest store 0x110912

Base: `ad4b4a71f0f16dbad3252dcfc5f277a14500013a`. This is the video_core side
of an ownership protocol plus its regression. **Native guest integration is
pending E1; this branch does not make the unmodified ad4 guest stores safe.**
No new NRO is built or promoted.

## Instruction and producer provenance

The bank reuses Env, real BufferCache, VMA, Vulkan transfers and MemoryManager
from the existing DirtyScanner/readback regression. It uses lavapipe in WSL
ext4 with clang-19/libc++, with the explicit no-trap PC PageManager used by that
bank. A device buffer is marked GPU-modified and filled on GPU with `0x22`.
BufferCache::ReadMemory / DownloadBufferMemory then records a real transfer,
waits for the GPU and enters the real Core::MemoryManager::TryWriteBacking.
Only observation/gating calls are added to that PC function; its mapping lookup
and physical-backing memcpy remain the implementation under test. Guest writes
use the guest virtual mapping; writeback uses its real physical alias.

A different OS thread executes the exact six original x86 bytes
`c5 f8 11 44 2f 14` at the executable address `0x110912`:
`vmovups %xmm0,0x14(%rdi,%rbp,1)`. Those bytes are also verified in the historical
1686 memory capture at guest address 0x110912. RBP is a non-frame index (`0x40`),
RDI is `0x50400000`, and the unaligned 16-byte destination is `0x50400054`.
The source is `a0..af`. A ret replaces the following instruction solely to
isolate this store; this does not run the surrounding lifted game or its native
thread scheduler. The ad4 B1 source at code_018.s has the same instruction and
`dmb ish; str q0,[x28,x16]`, with its source hash checked against the sealed
manifest. This PC experiment does not establish weak ARM hardware ordering.

## Required order and deterministic controls

For this test the download owns the overlapping interval first; a guest store
attempts afterward while TryWriteBacking is entered. Expected retirement is:
GPU copy -> backing memcpy -> release download ownership -> guest VMOVUPS.
Final bytes must be `0x22` throughout the 4096-byte resource except offsets
0x54..0x63, which must be exactly `a0..af`.

The hook pauses inside the real TryWriteBacking, allowing a reliable overlapping
transaction rather than depending on random scheduling or C++ data-race UB.
Release/acquire flags order the two concrete memory writes in the controls.
The copy thread and guest thread IDs are recorded and verified to differ.

- Baseline ad4 buffer path, raw store: exits 42, exactly 16 wrong bytes. The
  original readback overwrites the completed guest store with older GPU bytes.
- Lease acquired only at TryWriteBacking: exits 42, the same 16 wrong bytes.
  The guest has already written by then; locking just the final memcpy is late.
- Fixed path and participating guest store: exits 0, zero wrong bytes. The
  writer is observed waiting on the same interval table while inside readback.
- Fixed async-named entry: exits 0, zero wrong bytes. The implementation now
  retires that entry synchronously; this is not a pending-callback overlap claim.
- Fixed video_core with a raw/uninstrumented guest store: exits 42, 16 wrong
  bytes. This negative proves that a renderer-only mutex cannot protect ad4.

All other resource bytes must match the GPU pattern in every case. Positive
runs also acquire a disjoint interval while the download is leased, proving
that unrelated byte ranges can progress. The existing real-overlay readback /
DirtyScanner controls pass with the fixed code and uninstrumented MemoryManager.
The three affected Switch objects compile and pass the TLS/forbidden-ISA audit;
this is neither a final NRO link nor a console execution.

## Video_core delta

`lift_vc_memory_write_acquire(address,size)` / `release(token)` are supplied by
the backend, with declarations in runtime/switch/source/lift_vc_memory_lease.h.
A fixed 256-slot interval table serializes overlapping writers. A zero token
is failure; invalid/duplicate release fails closed. Disjoint ranges are allowed;
full capacity applies backpressure. Tokens, rather than OS-thread ownership,
identify transactions. The table uses no per-store heap record or TLS; the inherited CP command channel
is not claimed to be allocation-free.

Buffer downloads acquire before recording the transfer, retain ownership across
Finish and TryWriteBacking and release after bookkeeping. Buffer copies capture
addresses and their copy vector by value; no deferred lambda refers to dead
stack locals. Buffer and image guest writebacks now complete synchronously,
including async-named paths, so a copy cannot survive ownership retirement or
require a future submit to make a waiting guest progress. Texture writeback is
also guarded; its existing content regressions pass, while the adversarial
0x110912 overlap test specifically exercises the real buffer download path.
This deliberately gives up asynchronous guest-copy completion; its cost is not
measured as menu FPS here.

## Contract E1 must implement before native-guest composition

1. Before an ordinary guest store to an overlapping pending-download range,
   acquire using the **normalized guest byte offset**, with the full write size.
   For 0x110912 this is RDI+RBP+0x14 and 16 bytes, including any unaligned/cross-page
   portion. Execute the original store only after successful acquisition, then
   release exactly once after every fragment and its required B1 ordering.
   Zero/failure must not fall through to an unprotected store.
2. Preserve all live ABI2 guest registers, SIMD state and flags around the helper
   calls. In particular q0 contains the value to store and x16 its computed
   offset; both are caller-clobbered by a normal C call. Keep the existing dmb;
   it supplies TSO ordering, not ownership. Rewriting only that barrier cannot
   fix the reproduced lost update.
3. Cover all ordinary translated stores that can reach a leased range, plus HLE
   and asynchronous host writers. A raw writer is the passing negative control.
   Acquire while holding no HLE/service lock; do not call video_core, yield,
   invoke guest callbacks or acquire renderer locks while a guest store token
   is held. A blind lock around only an HLE handler excludes no ordinary store.
4. The byte-ownership identity must match on both sides. The tested virtual /
   physical alias is one mapped guest interval. If additional guest virtual
   aliases exist, normalize them to the same underlying bytes or otherwise
   synchronize their mapping; unrelated VA keys are not sufficient. Mapping
   teardown and exceptional exits must not leak a live token or reuse backing.
5. Preserve existing dirty tracking/epochs for guest writes. This interval
   protocol addresses concurrent copies; it is not a complete replacement for
   GPU/CPU ownership reconciliation, upload snapshots or content invalidation.
   No naive "no pending ranges" fast-path check may race a new download intent.
   E1 may optimize admission only with an equivalent atomic protocol and tests.

The actual ad4 corpus is untouched here. E1 must integrate and audit the store
hooks, provide a deliberate CPU-only provider for its mock gate if needed, and
retest the native runtime. E2 must verify the exact composed ELF has one real
provider for both sides of these two new C symbols, then audit ABI/TLS/ISA and
run on hardware. There is no silent no-op renderer provider when graphics is
active. Until that integration, native two-core graphics remains unvalidated.

Reproduce on ext4:

```
/usr/bin/python3 /home/icasula/e3-t37-readback-race/scripts/t37_build_readback.py /home/icasula/e3-t37-readback-NEW
```

Full binaries/logs reside at the run path in results/identity.json. Committed
results include final bytes, expected bytes, exact commands, source and binary
hashes, disassembly, negative diagnostics, original controls and Switch audits.
