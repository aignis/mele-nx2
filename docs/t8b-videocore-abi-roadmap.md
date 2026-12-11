# T8b roadmap from accepted runtime ABI (read-only review)

Reviewed runtime/switch/source/lift_videocore_abi.h at E2 SHA
74fafc6096b9fe0b304e1869709409d149c2f727; no modifications to E2 or integration.
T8b is not implemented by this checkpoint and is not part of the standalone NRO.

Export one static archive libshadps4_videocore_sw2.a using the validated renderer,
recompiler, sirit, glslang and support object inventory, replacing standalone main
with a small C ABI adapter. Preserve GPL attribution/license requirements when
linking this renderer into a distributed program. Avoid duplicate singleton/core
stubs and competing Vulkan ownership with the runtime's current renderer.

Six required extern C entry points:
- lift_vc_init(nwindow,width,height,guest_base,guest_size): bind the runtime-owned
  arena (never malloc a second guest arena), initialize instance/scheduler/Liverpool/
  rasterizer/swapchain, translate through the supplied base, submit InitSequence350
  exactly once and wait for initialization completion before returning success.
- lift_vc_register_buffers(start,count,addrs,attr): validate pointers/count/overflow,
  snapshot registration data, retain pixel_format/tiling/width/height/pitch, and
  update the VideoOut descriptor registry under synchronization. Present must use
  this registry's requested buffer, not whichever CB happened to be drawn last.
- lift_vc_submit_gfx(dcb_spans,dcb_count,ccb_spans,ccb_count): validate all spans;
  guest_addr is an arena offset, while words is already a HOST pointer. Do not
  translate words a second time. Preserve span ordering and DCB/CCB pairing;
  reject malformed counts through an explicit return error, never drop commands.
  ABI lifetime expires at return: copy or drain every referenced span first.
  Liverpool::SubmitGfx enqueues work; by itself it does not guarantee consumption.
  Its copy-buffer setting or adapter-owned storage held until GPU completion must
  be used. Frozen replay's WaitGpuIdle can initially provide conservative safety.
- lift_vc_present(buffer_index,flip_arg): resolve registered descriptor/target,
  finish required writes and transition/blit/present via existing VI path. Keep
  flip_arg in ordered completion bookkeeping for the runtime's frame lifecycle.
- lift_vc_invalidate_memory(guest_addr,size): validate bounded arena ranges and
  enqueue/merge explicit invalidations, apply before subsequent consuming work.
  CPU callers must not mutate TextureCache/BufferCache concurrently with submits.
- lift_vc_shutdown(): stop accepting work, drain queued stage/submit/present jobs,
  wait GPU idle, flush/fsync logs, then destroy resources in reverse order. No
  process _exit from the library; runtime owns applet and final process lifetime.

Concurrency: ABI explicitly permits register/invalidate during command-processor
submission and presentation. Serialize actual renderer operations on one owner
thread; copy registration/invalidation payloads into an owned queue under a short
lock. Avoid waiting for the owner while holding a lock it needs, including callbacks
from the Liverpool GPU thread. Runtime already owns its asynchronous FIFO depth2;
archive must not silently add an unbounded queue or retain caller-owned spans.

Mapping limitation: frozen T8a currently knows capture ranges. Live ABI provides
base+size but no map/unmap callback; define which arena regions are valid and how
unmaps affect validity before treating entire arena bounds as mapped. Invalidation
alone is not a mapping lifetime contract. Follow #404 explicit dirty/re-upload,
without recoverable page-fault handling on Switch. #431 follow-ups remain at E2:
null addresses/lengths in capture_list and drained shutdown staging.

First validation after architecture review: link ABI symbols without duplicate
Vulkan owners, check_nro+five-instruction scan, then the required runtime/QEMU gate
before console. Standalone T8a's PNG historical mismatch is still unresolved and
must remain visible rather than being treated as a passed graphics gate.

First archive/backend and link-only checkpoint now exists; see
[t8b-library-firstcut.md](t8b-library-firstcut.md) for implemented behavior, evidence,
and unresolved pairing/mapping contracts. This does not claim live-game acceptance.
