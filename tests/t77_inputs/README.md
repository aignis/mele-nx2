# T77: inputs to the zero-producing reconstruction blocks

Base 4d323e05; parent evidence 45ce3de9. No production changes or new NRO.
The bank snapshots all four actual buffer bindings and push data immediately
before d12 and d13, then retains T72's complete written-image readbacks.
Approximately 15 MB of heavy input dumps remain outside Git under
/home/icasula/e3-t77-bank-20261125a/stages-001; identities and exact slices are
published. No guest execution or console-equivalence claim.

## Matched blocks and observations

Green block: workgroup (33,3), linear index 303 (uniform width=90).
Y sample (1062,96) is zero at guest plane 0x59906000; UV sample (531,48)
is (0,0) at 0x59d81800. This is within T72's green output ROI (708,64).
Control: neighboring group (32,3), index 302. Y (1030,96)=1;
UV (515,48)=(127,122). It is a nonzero-plane control, not a correct-image oracle.

The green block is not fed by an all-zero input buffer:
d12's 16 signed metadata words at 0x59fc19e0 are -8192 (0xe000).
Its pointer-table word at 0x59ff557c is 0x124a.
The first coefficient mask at 0x59ff99e8 is already zero BEFORE d12.
d13's four metadata words at 0x59fe3b38 are also -8192.
The component pointer tables at 0x5a984bec / 0x5abef51c both hold 0x123b;
the respective first masks at 0x5a98901c / 0x5abf394c are already zero.
UV component 1 uses the captured uniform's 633420-dword offset.

In the control, metadata begins [8,8,0,...] for Y and [0,0,0,0] for UV;
pointers are zero. The signed-negative metadata gate is not taken, unlike
the green group. The resulting nonzero plane samples are preserved.

The pointer arithmetic above is a CPU evaluation of the actual emitted SPIR-V
initial address expressions against the bound-buffer readbacks and push data.
Packed offsets at push byte 80 are zero. Y uses index<<4 U16 metadata words;
UV uses index<<2, NOT eight words per group inferred from allocation length.
Both shaders gate reconstruction on metadata<0 and load the coefficient
pointer/mask before the LDS reconstruction. Excerpts retain the actual IDs.
This is a static trace plus buffer observation; it does NOT record every
shader lane's post-load register or the OpImageWrite operand.

## Independent reference and limits

A separate CPU read of the original capture ranges matches every one of the
1152 uniform bytes for d12 and d13, byte for byte, against the GPU readbacks.
This verifies those uniform uploads and the independent width/offset inputs.
It is NOT an independent decoder reference for GPU-produced masks/coefficients.

The first suspicious data boundary is therefore the green group's negative
reconstruction flag combined with empty coefficient masks, already present
before texture reconstruction. The three zero mask words cannot be blamed on
a texture store or presentation conversion: they are buffer inputs.

However, their presence alone does not prove the complete causal chain to the
final zero pixels. T72's sentinel proves explicit zero output by d12/d13, but
we still lack either a validated independent decoding of this exact block, or
a per-invocation record of coefficient loads/LDS results/write coordinates and
values before image-format conversion. A nonzero value could conceivably be
misread, transformed, or addressed incorrectly later. We do not declare the
texture path correct, nor claim all coefficients or all upstream data are zero.

Exact missing independent datum: expected metadata, component pointers and
coefficient masks/payload for group303 of this capture, particularly the three
mask words listed above and the original d12/d13 GCN interpretation of them.
A matching PS4/upstream-correct plane or independent codec decoder with
correlated frame/block identity could supply it. Another movie scene or the
camera photo cannot. Without this reference, changing a zero-mask policy,
adding a chroma bias, forcing LDS values or patching a shader would be speculative.

## Validation and reproduction

Both Vulkan processes exit 0. Snapshot instrumentation preserves every ship
presentation byte. Menu1686 differs in 12 pixels at maximum one channel level,
inside the established 40-pixel/one-level PC rounding control.
The bank reuses T62's frozen 09 PC generated sources and link graph, recompiles
only its diagnostic rasterizer with clang++-19/libc++, and preserves the Vulkan
transfer-to-host barrier before reading snapshots. The heavy payload is bounded
to 64 MiB per resource. It does not modify input buffers.

Run capture_inputs.py with a fresh directory under /home/icasula. Dependencies
are the retained T62 build graph and original 001/1686 capture manifests.
commands.json records compilation, link, execution and environment. Inputs,
push bytes, output planes, final PNG/RGBA and full SPIR-V remain in the bank.
The published excerpts strip only the persistent-cache's 80-byte envelope;
the shader identities are recorded. Published JSON preserves all selected
metadata, pointer arithmetic, sample values, uniform comparison and hashes.

No general divergence against an independent expected coefficient datum was
demonstrated, so no fix or before/after improvement PNG is claimed. Existing
T72 PNGs remain the visual baseline and control.
