# T87: reconstruction of center303 and control302

No production code or NRO changes. Baseline remains09 video_core4d323e05.
Heavy outputs are external in /home/icasula/e3-t87-bank.

## Result

No discrepancy was observed in the audited GCN/SPIR-V branch, metadata-load,
low13 prediction, interpolation and final-output checkpoints. The zero comes
from earlier metadata inputs, not from a missing image read in d12/d13.
Neither original shader has IMAGE_LOAD/SAMPLE instructions: d12 has8 image
stores, d13 has4. Translated SPIR-V likewise has only image stores.

The center is Y(1072,112), chroma(536,56). For303, original GCN tests signed
metadata<0, which enters reconstruction. Metadata0xe000 is sign-extended to
0xffffe000. The original d12 V_CMPX_GT_U32 at0x7d4 compares0xe000 against
metadata&0xffff; equality skips the residual transform and takes prediction.
The later prediction block interpolates metadata low13 fields. The original
V_AND_B32 literal0x1fff at d12 PC0xb04 and d13 PC0xa78 is checked directly
against captured machine bytes, independently of the SPIR-V emitter.
There is no prior-surface fetch in this branch and no implicit chroma128 bias.

GPU checkpoints for the center emitter: metadata=0xffffe000; low13=0;
interpolated prediction=0; weighted/rounded value=4; shifted value=0.
Eight actual neighbor loads and their U16 indices were measured per shader.
All Y neighbors read0xffffe000. UV reads0xffffe000 or0x6000; every low13
field is0. Every measured value equals both the pre-dispatch bound-buffer
readback and the ORIGINAL capture at that exact address. Thus the homogeneous
zero-prediction case in original GCN computes0+4, then>>3, then median/clamp
with0/255 gives0. The measured SPIR-V stages and unmodified final planes agree.
This is a selected-checkpoint audit, not an instruction-complete GCN interpreter.
No earliest divergent operation exists among the checkpoints checked here.

For control302, metadata starts positive8 in Y and0 in UV; the signed gate
skips d12/d13 entirely. The entire control region is unchanged from d09/d10:
1024 Y bytes and512 interleaved chroma bytes. Its center is Y=1,V=131,U=120.
These are previous plane contents preserved by the skipped dispatch, not a
prediction newly loaded by d12/d13. Initial capture control metadata was0;
the positive Y flags are observed in the pre-d12 buffer readback.

The earlier dependency for303 is metadata at0x59fbf400 (16 U16 per group)
and0x59fe31c0 (4 U16 per group), including every neighbor address recorded in
analysis.json. All these observed0xe000/0x6000 words already exist in the
original capture, with zero prediction/DC fields. Even where earlier replay
passes can write metadata, the relevant observed values agree with capture.
This does not identify their last writer before capture or prove that these
fields should contain a particular nonzero number. T86 independently confirms
that the intended frame center is dark/neutral rather than green; the next
missing boundary is the pre-capture producer/meaning of these metadata fields.
Changing texture sampling, adding a chroma offset, or substituting old plane
values in d12/d13 is not supported by this audit.

## Reproduce

Requires retained T62/T77/T78 banks, original001/1686 fixtures, clang++19/libc++
CI build dependencies, local spirv-as/spirv-val, Xvfb and Vulkan lavapipe.
From this directory run, using an external ext4 bank directory:

    python3 build_swap.py /home/icasula/BANK
    python3 probe.py /home/icasula/BANK
    python3 baseline.py /home/icasula/BANK
    python3 analyze.py /home/icasula/BANK /home/icasula/RESULTS

build_swap.py recompiles only shader_util with the retained T77 compile/link
commands; it changes shader module loading exclusively in the diagnostic bank.
No shared upstream file/object is edited. It recognizes both original modules
by whole-code FNV64 and substitutes assembled/validated diagnostic modules.
probe.py adds a Function variable holding one selected existing result and
encodes it into successive output rows as four bytes of that SAME invocation.
Each shader invocation preserves original control flow, operand arithmetic,
input buffers and LDS operations. Only its final image writes are replaced.
Final probe images are measurements, not visual regression images.

The0x12345678 sanity probe reconstructs bytes78,56,34,12 exactly. The Y probe
is the emitter covering the center column; UV exports that output invocation's
checkpoint into BOTH RG channels deliberately. Those duplicate channels are
not independent measurements of U and V invocation registers. All shared UV
metadata words are recorded; the final unmodified center's two channels are
both0. Do not interpret the duplicate probe channels as native color values.

Probe selection: metadata Y803/UV704; low13 Y1080/UV1121;
prediction Y1257/UV1214; weighted Y1324/UV1260; shifted Y1339/UV1282.
The Y weighted checkpoint maps to the center's first-row output. The selected
UV interpolation output is zero like the other outputs in this homogeneous
case; this audit does not assert a full per-component LDS producer mapping.
Eight raw/index checkpoint pairs per shader are explicit in probe.py.

baseline.py substitutes the ORIGINAL modules and checks001 byte equality and
1686 within the established40-pixel/one-level rounding tolerance. Numeric
controls and hashes are retained. Only code, method and selected numeric
results are published: no image, video, raw plane, memory or shader dump.

An initial LD_PRELOAD module hook crashed before shader creation; it is not
part of the delivered method. The working source-level loader and its sanity
probe supersede that attempt. Failed logs remain outside Git in the bank.
