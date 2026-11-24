# E3 submit getter / JoinOverlap VMA failure

Contract and E2 binding: [delivery](../20261124-gc-submit-fatal-binding.md).
Run: `/home/icasula/e3-gc-submit-test-20261124release` (ext4, clang++-19/libc++).

`verify.json` covers 33 calls, initial dry scan and age boundary 32, per-call reset,
logical eviction versus physical destruction, real queued E2 sink, and two injected
VMA failures in the productive JoinOverlap replacement creation path.
`decoded-samples.json` contains actual decoded kind 14 samples, not hand examples.
The inherited ABI headers are compared byte for byte with the ABI-closed 769f229e
bank; only the changed buffer_cache/buffer/vk_instance consumers are rebuilt.
Point 2 fatal sources are extracted byte for byte from accepted 02cb8240, then the
E3 fatal binding is applied. E1 fixtures and E2 production writers are untouched.

normal: complete fusion and GC plus 32 sub-threshold calls, no loss.
abort: 28 records queued / 0 written at injection, final drain before SIGABRT.
abort-full: 256 queued / 0 written, 73 rejected records, minimum/context survives
in the same E2 preopened journal. The missing result event must not be fabricated.
Both aborts preserve the source `(id=5,generation=6,size=65536)` and request 7,
origin replacement, requested/final 131072 bytes; no replacement BUFFER_CREATE,
no JOIN and no physical destroy for the source. Every trace has terminal final=1,
queued=0, fsync_errors=0 and write_failed=0 after the terminal hook.

The sink is the actual E2 lift_session implementation plus a host-only wrapper:
normal flushes each 64 attempts to model a sampler, abort variants never sample.
The injection substitutes only vmaCreateBuffer's result, not the caller path.
One existing validation warning (VkDeviceCreateInfo-pNext-pNext) is tolerated;
there are no new VUIDs. RTX validation is outside this task by decision #616.

Exact compiler/link commands and source/binary SHA-256 are supplied.
Reproduce with `python3 scripts/t8_gc_submit_test.py <new-ext4-dir>`;
verify with `python3 scripts/t8_gc_submit_verify.py <dir>`.
Candidate integration remains E2-owned: invoke the fatal binding after point 2
and E2 VMA JSON overlay, then include the header/getter in its sampler.

`switch/result.json`, el objeto y su desensamblado corresponden al ajuste Switch
posterior: cero MRS TPIDR_EL0, cero símbolos TLS y uso de svcGetThreadId.
La auditoría del NRO completo sigue siendo responsabilidad de E2.
