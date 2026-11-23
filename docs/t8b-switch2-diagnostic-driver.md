# Switch2 diagnostic driver from13433aad

Artifact: dist/me1-t8b-backend-replay-diag.nro (17539128 bytes).
SHA256 f72b6f8641169c4f6d4187e03d323866e5e37d98afba3468696f647d90583fe3.
Reproduce in WSL ext4 with scripts/t8b_build_driver_diag.py. It refuses an existing
build root; T8B_DIAG_BUILD_DIR can select a fresh ~/ path. Uses the accepted nodrain
archive SHA c1a5eb18..., copies it to the new build root and replaces only the backend
object and the Instance adapter object in that private copy. No release .a is exported.
Use this diagnostic packager with this branch's driver, not the old release packager.

0-byte log explanation and limits

8b8deacf main opens sdmc:/me1/t8b-replay.log with freopen(stdout,"a") and then
freopen(stderr,"a") before START. Both are independent writable opens of the same
SD file. A failure of the second returns1 immediately, leaving the file created
by the first at0 bytes. No error/errno is logged on that path. Switch SD filesystem
writer contention is the leading explanation; the old logs cannot prove its errno.
A crash in setvbuf before START is also not excluded by a zero-byte file alone.
The older standalone unchecked second freopen also explains why its stdout stage
markers survive but T8_BRIDGE stderr markers are absent. Do not conflate this
startup logging defect with its later Vulkan initialization crash.

The diagnostic opens its log ONCE via open and writes/fsyncs MAIN_ENTER from the
first call in main. One devoptab writer routes stdout/stderr to that same descriptor;
no freopen, no duplicate writable stream. Driver messages use descriptor writes
rather than printf FILE state. A TWO_WRITERS probe on a SEPARATE empty scratch file
sdmc:/me1/t8b-two-writers.probe records first/second fd, errno and fsdev Result to
confirm or reject the writer-lock hypothesis on console. It never reopens the log.
Primary path: sdmc:/me1/t8b-replay-diag.log; fallback sdmc:/t8b-replay-diag.log.
If neither opens, svcOutputDebugString remains the fallback; persistent SD logging
cannot be guaranteed for unavailable/broken storage or system termination.

Arena

The old driver already used malloc(size+64KiB-1) followed by manual alignment.
__nx_heap_size=0 retains the loader-provided heap override under libounce, just as
the working standalone/runtime. Do not call svcSetHeapSize/custom initheap (#19).
A0-byte log before START is not evidence of a2.14GiB malloc failure: START was
flushed/fsynced BEFORE allocation. New code logs loader override address/size and
svc total/used memory, malloc return/errno, and falls back to aligned_alloc64KiB.
Exactly one arena backing is borrowed by backend and freed only after shutdown.
Capture bytes, header, arena zero/load and progress remain distinguishable.

Initialization ordering from f952/accepted Switch overlay

Instance ctor: CreateDevice -> CollectPhysicalMemoryInfo -> CollectImageFormatInfo
-> CollectToolingInfo -> return. CreateDevice already creates VkDevice, initializes
dispatcher/queues, then CreateAllocator/vmaCreateAllocator BEFORE format warnings.
Immediately after the final D16UnormS8Uint warning the remaining loop returns;
CollectToolingInfo calls physical_device.getToolProperties (NVK is not excluded).
An empty successful tooling query logs nothing. Thus the old log ending there
cannot distinguish tooling query failure from subsequent Scheduler/Rasterizer work.
Scheduler builds timeline semaphore/command pool/worker buffers and starts its
priority thread. Rasterizer constructs page manager, buffer/texture caches and
pipeline cache. Swapchain constructs surface/images/presentation resources. Only
then comes InitSequence350; old logs show no captured SubmitGfx completed.

Probes and crash handling

Backend init has BEGIN/END for Instance,Scheduler,Rasterizer,Swapchain,InitSequence350.
Driver has BEGIN/END+fsync for arena,capture load,init,register_buffers,submit,present,
invalidate,shutdown. Compiler -finstrument-functions adds entry/exit probes only
when rebuilding the existing accepted Switch Instance adapter TU. Sources/overlays
are not edited. Hooks select CreateDevice,CreateAllocator (label VMA),physical
memory,format and tooling queries by symbol address. Function END is a compiler
exit marker, which can also occur during unwinding; do not read it as result=success.
The private archive's other116 video_core/recompiler objects are unchanged.
Existing runtime/switch/source/crash_report.c is linked unmodified, with its own
128KiB exception stack and descriptor accessor; LIFT_CRASH records PC/LR/FAR/ESR
and registers without taking the diagnostic logging mutex. std::set_terminate,
std::exception and catch(...) emit persistent markers; terminate uses svcExitProcess.
The crash handler does not return from exception. No framebuffer console.

Validation

devkitA64 build/link, final nm -u empty,6 real ABI functions,check_nro PASS;
axflag,xaflag,cntvct_el0,gcspr_el0,tpidr2_el0 all0;consoleInit symbol0.
Evidence: out/e3-t8b-driver-diag-20261123/{summary.json,commands.json,*log,
instruction-counts.json,tooling-probes-disassembly.txt}. Build ext4:
~/e3-t8b-driver-diag-v2-20261123. Initial attempt using the PC Instance TU failed
link on ImGui shutdown; preserved at ~/e3-t8b-driver-diag-20261123. Corrected by
using the already validated Switch adapter, not by adding a new upstream patch.
No console execution yet; no claim that the underlying Vulkan crash is repaired.
Retrieve diagnostic log plus sdmc:/me1/t8-upstream.log after console execution.
Input remains sdmc:/me1/flip_1686.me1cap;30s viewer timer starts after first present.
No FTP, integration/me1 or old worktree dist changes.

