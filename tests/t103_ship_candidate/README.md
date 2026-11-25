# T103: final bounded attempt; graphical NRO candidate blocked

Outcome: no justified correction found. No production patch or NRO is delivered. The selected d11 predictor preparation agrees with the original operations for the observed data. Existing corruption remains. This is the negative outcome explicitly allowed by T103, not a candidate for E2 to compose. Only diagnostic scripts and numeric evidence are published. PNGs, raw capture/image data, shaders, binaries and logs remain external.

## Predictor preparation before d11's clamp

T99 already established the original -5+0 ->clamp0 store at PC2c0 and d13's acceptance of that resulting zero neighbor. T103 checks the previous missing producer/consumer boundary in LDS, including actual SAME-VALUE LDS stores. Four gated runs observe the existing original DS_WRITE2_B64's second64-bit write, with one execution each, preserving original values and full frame hash.

For group2 (second chroma metadata table), the target303 is lane33,row3, diagonal iteration36. The previous iteration35 processes left302 at lane32,row3 and above213 at lane33,row2. Left302 loads metadata DWORDs0,0, skips the signed-negative arithmetic branch and writes zero metadata-derived components to its LDS slots. Above213 loads e000e000,e000e000 and processes zero residuals with zero prediction, writing zeros. Current303 loads e000fffb,e000e000 and again writes zeros after the verified clamp. Every selected metadata input also matches the archived capture directly.

Original GCN at shader56e39500: PCd4 DS_READ2_B32 reads from lane*16-64 with DWORD offsets13/14; for lane33 these are LDS bytes516 and520. They are left302's byte512+4 and+8. PC100 DS_READ_B64 reads own bytes528..535, whose high DWORD is above213's stored word at532. PC108 DS_READ_B32 reads own byte540. PC2dc DS_WRITE2_B64 writes at lane*16 with offsets0/1 in8-byte units; its second destination is520 for lane32 and536 for lane33. PC2ec S_BARRIER separates iterations. The translated access-chain addresses and packed values match these original instructions; their machine bytes are checked directly from the capture.

The current measured left loads equal the left store's packed components, and the own high DWORD equals above213's packed components: all0. T103 observes the producers, rather than labeling missing writes as zero. The source packing follows the original register preparation: new LDS word1 packs third/fourth metadata components; word2 packs the old high component and the second reconstructed component. These are exactly the fields used in T99's predictor. The first-block0 sample also measures a zero store, but is NOT used to claim that initial/unwritten LDS must be zero on original hardware. This is a selected defined producer/consumer chain, not a whole-shader interpreter or proof about arbitrary uninitialized LDS.

No first divergence exists among the checked preparation steps. A generic change to DS offsets, packing, signed extraction or clamp would alter behavior that matches the original operations here. A chroma bias or per-asset substitution is unsupported. The outstanding technical blocker is the earlier expected decoder/reference state: these measured zero metadata-derived predictor inputs have no demonstrated disagreement with the original operation, despite the wrong full movie image. There is no supported general renderer correction to promote.

## Full PNG review, RAD and menu

External directory /home/icasula/e3-t103-frames/png contains complete1920x1080 control/RAD PNGs and3840x1080 pairs for Bink frames2,3,4. RAD native2880x1620 PNGs are retained too. The official local player decodes the complete original asset from its beginning; GL uploads2,3,4 are saved before display scaling. Public FrameNum/LastFrameNum relations are checked for all three, and frame2 FNV99a9cb80fab255cb matches T86/T92. Captures001/002/003 are independently linked to Bink2/3/4 by retained/public counters. Final CB_COLOR0_BASE is parsed independently for each:55c20000,56420000,55c20000.

The final full panels were visually inspected. Frame2 retains the same green blocks, dense colored stripe/noise over the hull and incorrect core as T92; RAD has coherent blue-gray plating and a white/cyan core. There is no repaired region or improvement. The separate cold replays for frames3/4 are almost entirely green while the corresponding RAD frames retain the coherent ship. IMPORTANT LIMIT:002/003 are replayed in separate processes and lack preceding GPU surface history; these comparisons are baseline diagnostics, NOT passing or comparable stateful consecutive-frame validation. They must not be reported as a new regression caused by T103. No candidate survived to require that stateful acceptance test.

Descriptive whole-frame RGB MAE versus bilinearly resized RAD: frame2=31.16278678, frame3=57.99985082, frame4=58.07976112. Green pixels respectively244350,2069564,2069400. These metrics do not replace the full visual review. Image comparison uses the replay's own PNG export, which performs the target-format channel conversion; directly interpreting the raw file named RGBA as PIL RGBA gave a swapped-channel preview and was corrected before final comparison. The authoritative raw hashes are unchanged.

Menu1686 renders the planet and PRESS ANY BUTTON correctly in the complete PNG. It differs from retained T77 in15 pixels, maximum1 channel level, within the established40-pixel/1-level rounding control. This is preservation of the09 menu, not evidence of a ship correction or console validation.

## Hashes and publication scope

All four LDS probes and the unprobed001 control retain the exact present-0 raw hash:

e222d89381b99468ba5b3cf91dae5b9dd617bb0e57d3fcb64db44c01c990a881

lds.py uses the retained T99 diagnostic binary/CI build graph and actual bound-uniform readback after the existing d11 completion. It changes only a gated diagnostic uniform tail; original LDS stores and image output stay intact. Earlier dispatches see no active marker. The counter identifies each selected LDS execution and its old/new64-bit values. Instrumented modules pass spirv-as/spirv-val. No extra pre-d10 wait, shader bias or cache fix is introduced. All preparation assertions, source checks, PNG metrics, frame hashes and menu checks are reproducible from the scripts.

Reproduce: lds.py /home/icasula/e3-t103-lds; frames.py /home/icasula/e3-t103-frames; visual.py FRAMEBANK OUT with the retained Pillow dependency library path; analyze.py OUT. Dependencies remain absolute and external, explicitly named by the scripts. results/evidence.json lists external PNG/log SHA256 values. No QEMU instance/reservation is used. No production SHA is sent for NRO composition: this branch contains only evidence of the blocked attempt. The limit in#637 is respected by closing this task without another writer investigation or unsupported repair.
