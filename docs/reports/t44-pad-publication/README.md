# T44: publish pad snapshots outside IO4 with write ownership

Base: `93cc3eb6dbba0fae9a44fd9d632ec7b1e00afb47`. This delta closes the concrete 120-byte pad writer reproduced in T40. It covers both `scePadReadState` and `scePadRead`, the only callers of `fill_pad_data`. The translated corpus, B1 barriers, store thunks and GPU readback implementation are unchanged.

## Result and publication order

The HLE validates arguments, consumes one sample, applies IME masking, captures its timestamp, fills a private 120-byte stack snapshot and consumes pending input state under IO4, in the original order. It assigns a FIFO ticket there, preserving the serialization of the two pad-read operations. Invalid calls assign no ticket, consume no sample and perform no guest write. The existing return values remain 0 for ReadState and 1 for a valid Read, including requested counts 1..64 (one fresh sample, as before).

After releasing IO4, the call waits for its publication turn. The separate publication mutex protects the condition/predicate only; it is unlocked before requesting the lease. The publisher reserves the **normalized guest offset and all 120 bytes**, copies the complete snapshot, releases the token exactly once, then advances the turn and wakes the next publisher. No IO4, service or publication mutex is held across acquisition, copy or release. No device callback or guest callback occurs while this token is held. The snapshot remains on its caller's stack until synchronous publication completes.

Tickets never reset during `me1_io_reset`, because an earlier snapshot can still be waiting for a readback. Ticket exhaustion and invalid provider tokens abort before an unprotected publication. Provider-free cooperative/VC-mock modes retain the same staged/FIFO publication without requiring a graphics provider. The explicit `LIFT_GUEST_STORE_CPU_ONLY` bypass remains confined to the previously guarded diagnostic composition; native graphics uses the strong provider under `LIFT_GUEST_STORE_LEASE`.

## Real Vulkan regression

`tests/t44_pad_publication/build_vulkan.py` reuses the exact compiled T40/T37 lavapipe/video_core/VMA readback bank. Only the bank fixture and the real I/O C implementation are rebuilt. Candidate and negative banks differ in the I/O object: current source versus `git show 93cc3eb6:runtime/switch/source/lift_hle_io.c`, with the same compile flags and graph otherwise. Both use actual `me1_io_hle`, not a stand-in copy.

The test maps the real resource backing inode into two separate 4 GiB host arenas at the same canonical guest offset. Each HLE therefore receives a real arena base and `a[4]=0x50400054` or `0x50400ff8`, with both aliases sharing the virtual/physical backing used by real `TryWriteBacking`. The full GPU resource is 8192 bytes. A fixed sampler/timestamp and an independent 120-byte layout oracle verify every output byte, including zero padding and default gravity Y=9.81. The initial fixture oracle omitted that default; only the oracle was corrected before all final cases were rerun successfully.

The download owns the overlapping range before recording/copying. The observation hook pauses inside the real physical backing memcpy while the real HLE attempts acquisition. A wrapper checks the normalized interval, size and zero local service-lock depth; it forwards to the real provider. The test observes the writer blocked in that interval table and disjoint memory making progress. A third OS thread successfully takes IO4 while the HLE is waiting, proving IO4 is not spanning the blocked acquisition. Each of the two aliases consumes exactly one sample and acquires/releases exactly one token.

Four positives (ReadState/Read ? unaligned/cross-page) exit 0 and retain all 120 bytes; four controls using the actual baseline C implementation exit 42 and lose exactly 120 bytes. Other resource bytes must match the Vulkan-produced pattern in every case. Whole-buffer hashes, exact commands, logs, final and expected buffers are preserved in the evidence archive.

## Runtime controls

The focused host/AArch64 contract runs the mixed read operations concurrently three times per architecture. It blocks the first acquisition, allows the second call to consume its sample under IO4, and checks that the second cannot acquire/publish ahead of it. Release observations verify sample order 1,2,3,4 and unchanged return values. A reset during the blocked interval does not recycle tickets. Invalid calls consume no sample/reservation. Every provider call checks zero service-lock depth; a pthread mutex wrapper rejects taking a mutex while the test token is live. Zero and UINT64_MAX failure tokens leave all destination bytes untouched.

The existing complete I/O suite passes 402 checks with zero failures for baseline and candidate on both host and AArch64. Their complete stdout/stderr traces are byte-identical, covering native/internal IME masking and lifecycle, input, audio state, user service and validation precedence. Cooperative and CPU-only host compositions also pass all 402 checks with identical baseline traces and no provider linked. The B4 routing control passes for current service exclusion and rejects the old misc50 -> IO4 inversion as expected.

Three production devkitA64 I/O objects compile (native2 with audio/GFX, cooperative, native without audio) and pass the inherited soft-TLS/forbidden-ISA audit: zero TPIDR_EL0 reads and zero prohibited instructions. This is not a new full-corpus build, NRO, Horizon/NVK execution or menu FPS measurement. T40's translated corpus and IME boot evidence remain their original evidence; they were not rerun for this local pad publication change.

## Composition and remaining writers

Native2 graphics remains blocked. `pending-writers.json` pins eleven still-unreserved output paths in this I/O file, with source lines, sizes, addresses and IO4 ownership. The next concrete pad writer is `scePadGetControllerInformation` (28 bytes). Other entries include IME text/result, user-service outputs, audio state/time and localeconv. These are static source findings, not new race reproductions. The broader C/libc, file/read, wait-result, thread-init and asynchronous host-writer inventory remains uncertified; this local list does not claim to exhaust it.

`composition-coverage.json` and the updated T40 guard/generator diagnostic identify the next writer. They retain `host_writers_complete=false`. Historical T40 reports remain unchanged. E2 can integrate this functional delta, but must not bypass the native2 proof gate or promote an NRO on the basis of this local fix.

## Reproduction

Run sequentially in WSL with no other QEMU process:

```sh
python3 -B tests/t44_pad_publication/run.py NEW_UNIT_OUTPUT
python3 -B tests/t44_pad_publication/build_vulkan.py NEW_VULKAN_OUTPUT
python3 -B tests/e1_b4/run_io.py NEW_ROUTING_OUTPUT
```

The Vulkan runner explicitly depends on `/home/icasula/e1-t40-evidence/vulkan-checked` and its retained T37 object/link graph; it performs eight short runs. `commands.json` inside the archive records the complete tool arguments, link working directory and Vulkan/SDL/XDG test environment. `sdk-build.json` records the Switch flags. `source-hashes.json`, `artifact-hashes.json` and `evidence-hashes.json` pin code and evidence. Full test logs and final buffers are in `evidence.tar.gz`.
