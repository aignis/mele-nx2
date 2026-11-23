# Switch2 diagnostic driver from13433aad

## Member probes revision (2026-11-23, from fd5ca9e9)

Current dist/me1-t8b-backend-replay-diag.nro:17592376 bytes,
SHA25683aecbe7c5ca402792799e64e1c4b3dc31558990ca74eea67576e7f65d38254f.
Previous accepted binary is preserved as dist/me1-t8b-backend-replay-diag.fd5ca9e9.nro
(SHA256f72b6f86...). No release archive/backend source or upstream video_core edited.
Only switch_diag.cpp/.h and the diagnostic build script change executable behavior.

Compiler probes now cover buffer_cache.cpp,fault_manager.cpp,buffer.cpp,
vk_shader_util.cpp,texture_cache.cpp,vk_pipeline_cache.cpp plus the existing
Instance adapter. f952 has NO stream_buffer.cpp:StreamBuffer is defined in buffer.cpp.
Generated diag_probes.inc selects19 symbols (constructor aliases included), covering
BufferCache,FaultManager,Buffer,UniqueBuffer::Create,StreamBuffer,Vulkan::Compile,
TextureCache,PipelineCache and the existing Instance probes. nm -u confirms compiler
entry/exit hook references in7/7 instrumented object files. Existing accepted overlay
or stock source bytes are used without modification; only compiler probes are added.

The private ext4 backend copy adds t8b_diag_stack immediately at BEGIN Rasterizer;
the versioned backend.cpp is unchanged from fd5ca9e9. The same stack query runs
at initial main logging. Both log SP,LR,svcQueryMemory result,region base/size/state/
permission and SP minus region base. This reports the containing mapped region,
not a promise that all bytes in it are unused stack headroom.

Link wraps abort,raise,_exit,diagAbortWithResult. Each writes its symbol,arg/result,
caller LR and queried stack metadata directly through write+fsync,without log_mutex,
FILE,allocation or libc formatting. Original functions are called afterward;raise
also logs its return if it returns. ELF disassembly confirms abort->wrapped raise/
_exit and all four wrappers->real functions. These hooks do not cover direct SVC
process exits or process termination by the OS. Existing crash_report is retained.

Gates:check_nro PASS,nm -u empty,6 strong ABI functions,consoleInit0,
axflag/xaflag/cntvct_el0/gcspr_el0/tpidr2_el0 all0. Heap gate is stated precisely:
zero PROJECT calls to svcSetHeapSize. The SDK svc.o stub and one call inside the
stock __libnx_initheap fallback EXIST in both this ELF and fd5ca9e9. Disassembly
shows envHasHeapOverride bypassing the fallback; hardware log override=1 confirms
the relevant loader contract. No custom initheap/heap resize was introduced. Do not
claim that the ELF contains zero svcSetHeapSize symbols or zero total SDK references.
An overly strict initial symbol/reference gate was corrected after inspecting the
SDK caller; no code/binary patch was used to hide it.

Build:~/e3-t8b-driver-diag-members-20261123; evidence:
out/e3-t8b-driver-diag-members-20261123 (summary,commands,probes,wrapper audit/
disassembly,probe-object audit,compile/link/check logs). Diagnostic script defaults
to that fresh ext4 path;select a fresh T8B_DIAG_BUILD_DIR for reproduction.
Both final gates and exported SHA were checked. No console execution or FTP yet.
Read the same t8b-replay-diag.log and t8-upstream.log after hardware run.

The following section describes the PREVIOUS accepted revision and its historical
hash/build directory, not the current dist artifact.


Historical artifact: dist/me1-t8b-backend-replay-diag.fd5ca9e9.nro (17539128 bytes).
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

