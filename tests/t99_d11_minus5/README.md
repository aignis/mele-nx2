# T99: d11 replacement of -5, checked against original GCN

Diagnostic-only follow-up to T96 on original001/restored T77. No production change, repair, NRO or QEMU run. Only code/method and numeric results are committed. External banks: /home/icasula/e3-t99-bank (d11) and /home/icasula/e3-t99-d13 (d13).

## Effective store and conditions

Original shader guest0x56e39500, d11, PC0x2c0 BUFFER_STORE_DWORDX2 writes0x59fecaa8 once, workgroup(2,0), lane33. The original two-DWORD load at PC0x134 reads e000fffb,e000e000. Column33<90 and row3<51; the signed-negative metadata test at PC0x14c succeeds. Thus the EXEC branch containing the reconstruction/store is active. The row mask is04002001; tested bit1<<3=8 is clear. All four observed spatial predictor operands are0. These dimensions/mask and the initial packed word also match the original captured bytes directly.

PC0x1c4 V_BFE_I32 extracts signed13 -5. The original CNDMASK/add/sub/MED3 sequence at0x1e8..0x220 gives predictor0 with these measured operands. PC0x228 adds -5+0=-5. PC0x22c V_MED3_I32 computes median(0,-5,2047)=0: this is the operation removing the negative value. Remaining components also clamp to0. PC0x2ac packs0,0; PC0x2b8 V_BFI_B32 preserves flag mask e000e000 from the old pair and replaces low13 fields with0. The final store operand is e000e000,e000e000. Actual targeted DWORD changes e000fffb ->e000e000; selected U16 changes fffb ->e000.

analyze.py evaluates that selected original-GCN instruction sequence independently from the SPIR-V expression labels, using the SAME measured operand data. It checks the predictor, pre-clamp sum, clamped value, packed pair and exact store against GPU measurements. It re-reads the original machine words/operand fields from the archived capture and cross-checks the retained original-GCN decoder trace, including the store's exact first word is e0741000 and second word8000020b. The load is e0341000/8000050b.18 selected original instructions and the e000e000 literal are verified. No discrepancy is found at the audited boundary; this is not an instruction-complete GCN interpreter or independent implementation of the full codec.

V control: the same PC0x2c0, workgroup(1,0), lane33 writes the watched aligned DWORD0x59fe3b3c once, e000e000 ->e000e000, with residual/predictor/sum/clamp0. The counter distinguishes an effective same-value store from absence of a write. The central V halfword0x59fe3b3e is covered. Controls302 at U0x59fecaa0 and V0x59fe3b30 have zero store executions across all10 scalarized buffer-store sites in d11. No CPU writer is inferred from those zeros.

## Does the neighbor contribute to center U?

T96 traced center(536,56) through the original final LDS route: U producer lane7, central metadata0x59fecaae; its neighbor3 is0x59fecaa8. New d13 probes follow those SAME per-component producers and measure the neighbor validation/selection. The original GCN locations are mask0xab8, add0xae4, unsigned comparison0xb18 and CNDMASK0xb54 in shader0x56e36e00.

For U (and the corresponding V control), observed mask=ffffffff, delta=8383 and limit=383. The actual neighbor is sign-extended e000, i.e.ffffe000. Unsigned32 addition wraps to191. The rejection comparison383<=191 is false, so selection accepts THIS neighbor, not the fallback. Selected low13 is0. Consequently this neighbor participates as zero; the pre-d11 -5 does not survive into this prediction. T96 already verified every other selected low13 neighbor and the central low13 is0, giving center prediction0, rounded4 and final0. This task adds the missing store arithmetic and the specific neighbor-selection predicate, rather than inferring acceptance just because both alternatives happen to have equal bits.

302's entire16x16 chroma control block remains byte-identical to the original d13 image in every selection probe, and the complete d10 output remains byte-identical too. Original center302 retains U120,V131. No earliest divergent checkpoint exists among the audited d11/d13 steps. The zero is explained by zero predictor operands, the original signed clamp of -5, and the accepted zero low13 input to d13. Why those earlier predictor inputs yield the wrong full movie colors remains outside this selected-path audit; no offset/bias or shader repair is proposed.

## Preserved frame and instrumentation

Every one of five d11 runs (plain baseline, -5, V same-value control, U302, V302) retains EXACT full present-0 RGBA:

e222d89381b99468ba5b3cf91dae5b9dd617bb0e57d3fcb64db44c01c990a881

build.py reuses retained CI clang++19/libc++ compile/link commands. It adds a marker in the unused first compute push-constant float ONLY for d11 when T99_ON is set. The original shader does not read that field. The shader override is recognized by whole original SPIR-V hash. All4 compute source routes are covered. Earlier uses of the shared module therefore execute unchanged.

run.py preserves each original metadata store/value. A gated matching store atomically increments a counter and records old/actual operand, site/index, WG/lane and24 arithmetic operands into the existing unused32-DWORD uniform tail. For sites0/1 the source operands dominate the record write; other sites record the basic execution fields only. The readonly decoration is removed only for this diagnostic storage binding. The original tail and both zero-count controls are verified all zero.

The uniform record is copied from the ACTUAL bound Vulkan descriptor after d11's existing post-dispatch Finish. No extra readback/Finish is inserted before d10. An explicit shader-write->transfer-read barrier covers the record; the download receives a transfer-write->host-read barrier. This avoids the T88 readback perturbation and the separate readonly streaming-copy pitfall. The five exact frame hashes demonstrate preservation for this fixture, not production validation.

Eight d13 selection runs reuse the T96 gated producer-to-LDS method/binary. Only dispatch13 gets the marker; all earlier uses retain original store operands. They intentionally encode measurements into output images, so only their previous-d10 and302 controls are compared as images. No diagnostic PNG/raw image is published. All instrumented modules pass spirv-as/spirv-val. Counter1 provides positive execution evidence for both changed and same-value cases.

## Raw instruction control caveat

The decoder's InstControlMUBUF is NOT a raw second DWORD. frontend/decode.cpp:912 copies the instruction and then writes count/size fields (DWORDX2 count2,size8); frontend/instruction.h defines those fields over its upper bits. Thus its printed ctl high4200050b differs from original8000050b. analyze.py parses vaddr/vdata/srsrc/soffset directly from the ORIGINAL second DWORD instead: load{11,5,0,128}, store{11,2,0,128}. VOP3 second words are checked directly against the decoded fields. The diagnostic initially tried to equate the MUBUF control object with raw bytes, failed, and corrected that invalid comparison after inspecting decoder source. It is not a GCN/replay arithmetic divergence.

## Reproduce

Run build.py BANK, run.py BANK, d13_selection.py /home/icasula/e3-t99-d13, then analyze.py BANK OUT. BANK recorded here is /home/icasula/e3-t99-bank. d13_selection.py requires the retained T96 isolated replay, original shaders and validator tools; all absolute dependencies are explicit. Build and replay logs stay in the external banks, numeric records/hashes are committed. No QEMU reservation is needed or held. Remaining work is the earlier provenance/meaning of zero spatial predictor inputs and the full decoder discrepancy, not this matching clamp/store/selection sequence.
