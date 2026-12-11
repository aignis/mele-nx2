# 06 dirty scanner integration

Base integration/me1 7a302dff (05). Only accepted graphics paths from 4c3aa21d are imported. source-delta.json records previous and accepted SHA-256 for every imported file; all equal the accepted commit byte for byte. Comparison retains GetExtent; t8_prepare_overlay additions are additive. CPU/runtime, recipe, audio, controls, NWindow/crop, stack, corpus and indirect cache are unchanged. No Step3b or experimental Bink patch. Source import also synchronizes earlier library-only cache/drain sources with the accepted implementation.

build.sh fixes the exact 155076460-byte archive by SHA-256. Map identifies 185 members. Manifest records paths and hashes. ELF load payloads match NRO except its 128-byte header; alignment padding is zero. 05 retains its original hash.

check_nro passes NRO and ELF; undefined symbols empty. LLVM covers 50899519 lines with zero forbidden instructions. Two inherited libgcc SMSTOP hints remain as in 05, guarded by read-only __aarch64_have_sme byte zero, checked in this ELF.

Audio/stack/window pass from this worktree. QEMU icache OFF/ON contracts pass with 15s limits. Per #497 no long guest run is repeated for the exclusive video_core replacement. Accepted PC backend binaries rerun with clean caches: dirty/provenance regressions (120s limit), four Bink frames (240s limit, zero anomaly counters), cache IO/profile/serdes negatives (20s each) pass. These reused binaries are identified in graphics-tests.json; not rebuilt for this NRO. Initial cache fixture invocation errors were corrected with fresh directories, without product changes.

Raw evidence /home/icasula/e1-dirty-integration-evidence. Artifact local only; two independent closing reviews and hardware validation pending. No FTP. This does not establish a fix for upstream Bink green blocks or Horizon power-loss atomicity.
