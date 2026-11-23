# Stack-owned guest/HLE activation (multicore design step1)

Arguments and all return channels now belong to the caller's host stack. The
assembly passes LiftHleCall explicitly as the third C dispatcher parameter;
libm's FP return travels through an explicit LiftHleResult pointer. There is no
current-frame TLS mailbox/head. The integer-only legacy C helper wrappers own
automatic result objects. The lifted corpus's public assembly entry ABI is
unchanged; C/assembly consumers and layout asserts are rebuilt together.

Retired mutable globals: shim_args (304B), shim_ret (8B), shim_fret_set (8B),
shim_fret_bits (8B), plus unused _recomp_guest (8B). Retired per-crossing copy
A[38] and the save/restore-global-result workaround around usleep yielding.
Frame size336B (arguments/result), private bridge save area864B total. All32
SIMD registers and FPCR/FPSR are preserved, with d0 overridden only for an
explicit FP result; RAX and guest RSP+8 are the defined integer/pop outputs.
C->guest callbacks now also preserve the C caller's FPCR/FPSR using their
existing16B padding; the bootstrap entry preserves d8-d15 and FP environment.

Run on AArch64/QEMU:
`python3 tests/hle_reentry/run.py NEW_OUTPUT GENERATED_IMPORT_DIR`.
It compiles the real dispatcher, bridge, guest callback, CPU context getter,
math implementation and production quota/depth bodies. Guest/HLE/guest/HLE
nesting reaches depth3 with six crossings; deliberate name-cache collisions
check that captured activation metadata stays local. Integer and FP returns,
all full-width GPR/SIMD patterns, NZCV, PF/AF/DF, FPCR/FPSR, SP and exactly-one
return-word pop are checked. Callback ticks exercise the actual enclosing-HLE
quota guard. The previous96be21b trampoline is compiled as a negative; it
must report FRAME_ALIAS/ARGUMENT_OVERWRITE/FP_RETURN_ALIAS rather than merely
crash or fail to link. A callback also rebinds the active CPU context and
changes PF/AF/DF. Return restores the activation flags into the active context,
matching the previous bridge; a saved-entry-pointer negative must specifically
fail PF/AF/DF. No NRO is built.

Step2 remains necessary: scheduler globals/current slot/quota and HLE-depth
ownership; native-thread initialization/binding of the existing CPU-context
TLS; resolver nc_site/nc_shim/nc_name/nc_nid/nc_flags caches; last-shim/site and
trace/history counters; libc name caches, FIOS tables and service registries;
heap/equeue/videoout/PM4/pthread locks. Those values are not argument or return
mailboxes, but native concurrency still requires their separate ownership or
synchronization audit. This step does not make the entire runtime SMP-safe.
`lift_heap.c` and `lift_vc_*` are untouched. Old independent indirect-bridge
reference fixtures and historical patches retain their historical globals;
they are not linked into the production bridge.
