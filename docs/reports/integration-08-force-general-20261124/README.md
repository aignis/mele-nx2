# Candidate 08: Bink force-general barriers

Candidate tree `4054578d` is based on 07 and imports #5047 `d8795db7`. Runtime is identical to integration 07 `27310d1e`; the accepted #5047 archive is copied with only `backend.cpp.o` replaced by the reviewed 07 HUD object. 185 members in map; hashes and paths are in manifest/member audit. No GC or experimental native runtime is included. 1080p, GetExtent, Plus+Minus, audio and HUD remain as 07.

This is a diagnostic for the green Bink barriers; it does not promise to fix OOM or the black Shepard silhouette. Audio, HUD, visual result and stability on hardware remain to be assessed. Two independent reviews are required before FTP. 07 remains intact.

Audio host suite, check_nro and undefined-symbol check PASS. The prior cooperative QEMU gate reached IME at 480.759861 s, 3186 submits/presents, zero violations and no competing PID. Its source is 07 runtime with harness instrumentation and periodic input, documented by `gate-harness.json`; it does not execute this Switch GPU implementation. No new QEMU run.

ISA scan: zero MRS TPIDR_EL0 and zero axflag/xaflag/cntvct_el0/gcspr_el0/tpidr2_el0. Two smstop and SME instructions in libgcc are retained from 07 with `__aarch64_have_sme` zero in a read-only segment, as accepted for 07; see `sme-guard.json`. Five additional cntd opcodes in unwinder functions match the corresponding 07 opcodes; their reachability was not proven by this audit and they must not be described as covered by the SME guard. See `isa-audit.json` and `unwinder-cntd-comparison.json`. Function-level byte hashes differ across linked ELFs due to relocations; do not infer exact function equality from the opcode comparison.

Candidate was built in the existing 08 worktree, whose base predates the documentation-only integration updates. Promotion after reviews must preserve the current integration documentation. This NRO was copied to shared dist only after check_nro and read back with matching SHA-256; no FTP.
