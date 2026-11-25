# T89: minimum readback change causing d10 drift

No QEMU, production patch or NRO. Uses T77 replay with ORIGINAL shader modules.
Only this diagnostic method/code and numeric results are published.
External bank: /home/icasula/e3-t89-bank.

## Isolated operation and paired results

The minimum SUFFICIENT change tested is one scheduler.Finish() between
Rasterizer::BindResources(pipeline) and Pipeline::BindResources(...) for d10.
No ObtainBuffer, buffer/image transfer, shader edit, metadata write or modified
store operand is needed in that selected branch. Finish submits the pending
command buffer and waits, then d10 is recorded into the next command buffer.
This is the submission boundary introduced by T88's early readback.

The same binary runs both A=q:10,0,0,0 and B=q:10,0,0,3. Both execute identical
CPU trace code and identical non-submitting before-image snapshots; the ONLY
active mutation between A and B is the Finish call. Resources were already
prepared, but the compute dispatch and pipeline descriptors were not yet bound.
Every emitted shader module is checked byte for byte against T77 (excluding
the persistent-cache wrapper). No shader substitution loader is linked.

Native center values are separate U,V, read from GPU RG texture channels V,U:

- Center303 at chroma(536,56): before d10 U=0,V=0 in BOTH cases;
  after A U=0,V=0; after B U=124,V=130 in completed B runs.
- Center302 at chroma(520,56): before d10 U=0,V=0 in BOTH cases;
  after A U=120,V=131; after B U=124,V=130 in completed B runs.

The COMPLETE current and previous chroma surfaces before d10 also have equal
hashes in A and B, not just these four samples. The mapped streaming resources
observed before/after Finish (slots0,4,6: uniforms, lookup and flattened SRT)
retain their full FNV64 fingerprints. This excludes an observed CPU overwrite
of those mapped slices at the sampled checkpoints; other device-local state
is not covered by that statement.

The first divergent CONTENT observed is the d10 output readback. The prior
surface snapshots are identical, and the successful B post-d10 plane and final
RGBA exactly match T88's drifted baseline. The minimum causal host operation
is Finish; the first divergent GPU operation is the ensuing d10 dispatch.
This does NOT identify a particular internal scheduler/cache callback, GPU
load or image-store instruction as the ultimate defect. No claim is made
that Finish itself directly writes chroma pixels. Its command-buffer boundary
is sufficient to expose the bad dispatch with unchanged shader code.

Final RGBA SHA256:
A/T77 e222d89381b99468ba5b3cf91dae5b9dd617bb0e57d3fcb64db44c01c990a881
B/T88 751f7deb1eb9d0d6be7059e14ff52751fe545a1800f336284f0836d6bf9a0237
Difference:336211 pixels, maximum channel delta255. Both PNG and RGBA hashes
are retained per completed run; these are raw readbacks, not camera images.

Three A repetitions complete with exactly the A hash. Six identical B
repetitions give four completed executions with exactly the B hash and two
SIGTRAP failures(exit133), reporting invalid reads during d10. No completed B
run in this sample restores A. Thus completed corruption is repeatable, while
completion versus fault varies under the SAME binary/configuration. Failed
runs are retained numerically and are not discarded as successful tests.
Their missing post-d10/final readbacks are explicitly unavailable.

A negative control obtains the small readonly uniform buffer without submitting
(kind1): it keeps T77. A full T88-style metadata readback(kind2) includes the
early Finish and reproduces the bad hash when it completes. Post-d10 readbacks
and single pre/post-d09 reads in the exploratory bank preserved T77; these
exploratory runs are external and not used as paired primary evidence.

## Observer control: how before-d10 values are measured

A naive synchronous image dump BEFORE d10 already introduces Finish and
perturbs the result. Rebinding all resources after that dump repairs the
observer-induced drift, but also masks the condition being tested. Neither
procedure is used for the final pair.

The final q: method queues image->download-buffer copies before d10, restores
each image's original layout/access state in the SAME command buffer, and
DOES NOT submit or wait to read them at that point. The CPU consumes those
snapshots only after T77's existing post-dispatch synchronization. A therefore
has no new submission before d10 and retains the EXACT T77 final hash. In B,
the intentional extra Finish completes the already queued copies before d10;
the later CPU read reports those earlier pixels. Copy buffers remain alive
until the host read. Both branches use identical snapshot operations.

The method measures both previous reference image0 and output image1. Original
post-d10 dumps are unchanged. Failed B attempts can trap before pending
snapshots are written to disk; values for those attempts are not fabricated.
The field `final_RGBA_sha256` identifies present-0, the final captured-frame
presentation of this fixture. Other present-* files can contain earlier
presentations and are not substituted for a missing final frame.

## Reproduce

Requires retained T62/T77 graph/fixtures, CI clang++19/libc++, lavapipe and Xvfb.
All outputs must use an EXTERNAL directory under/home/icasula:

    python3 bank.py /home/icasula/BANK
    python3 run.py /home/icasula/BANK q:10,0,0,0 q:10,0,0,3
    python3 run.py /home/icasula/BANK q:10,0,0,0 q:10,0,0,3
    python3 run.py /home/icasula/BANK q:10,0,0,0 q:10,0,0,3
    python3 run.py /home/icasula/BANK q:10,0,0,3 q:10,0,0,3 q:10,0,0,3
    python3 run.py /home/icasula/BANK q:10,0,0,1 q:10,1,0,2
    python3 analyze.py /home/icasula/BANK /home/icasula/RESULTS

The observed four/two B completion split is a measured sample, not a promise
of that exact split on another run. analyze.py requires the primary comparison,
matching modules/surface hashes and repeated configurations; it keeps failures.

Option layout is dispatch,buffer-slot,post-dispatch,kind. Kind0 is no operation,
kind1 only ObtainBuffer, kind2 the selected T88 buffer readback+Finish, kind3
Finish alone. Prefix q: enables queued snapshots; m: retains the synchronous
observer/rebind control for investigation. `none` is the T77 control without
extra snapshots. Every run gets a fresh application data/cache directory.
Compilation replaces only the bank's diagnostic rasterizer object in T77's
link graph. No shared source/object, asset or guest execution is modified.
