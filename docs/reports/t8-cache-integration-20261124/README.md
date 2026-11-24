# 04 Switch 2 persistent cache integration

Base: integration/me1 7caaa2fec77c11e1d0f71ad183cfb0ac5e9e17cf. No source changes to CPU, guest runtime, audio, controls, NWindow or pthread wrapper. The only linked input replacement relative to 03 is the accepted video_core archive from 6f0e7a95 (drain completion plus persistent cache and Switch rename D1).

The exact command, environment, paths, sizes and SHA-256 values are in manifest.json and build.sh. Generated tables reuse the sealed inputs used for 03; symlink targets are recorded in the manifest. The response file is the same validated generic ABI2 corpus used by 03, not the unrelated 2afc539b optimization or Step 3b. Build output and matching patched nx2 ELF remain in the isolated ext4 worktree. The map is retained with its hash and all 185 linked archive member names.

GFX=1 GFX_BACKEND=videocore ME1_AUDIO=1, HEAP=1, NORING=1 and DEFINES are identical to 03. Makefile.runtime-lift is byte-identical to the base: archive whole-archive linkage, pthread_create wrapping, O2, software TLS, 1080p/crop, GetExtent and Plus+Minus remain enabled. The accepted archive provides the O2 backend.

Validation: check_nro PASS on NRO and matching patched ELF; nm -u empty; ELF executable-section scan has zero MRS TPIDR_EL0 and zero disallowed system register instructions. Linked-symbols.txt covers audio, NWindow, pthread wrapper, lift_vc entry points, mkdir/fsdev_mkdir, T8::Cache Read/Write/SelectProfile and pipeline serialization/warmup. Host contracts for audio, pthread default stack and Plus+Minus pass. isa-audit.json records the full objdump audit.

01, 02 and 03 were hashed before build and after publishing 04 to V:; all bytes are preserved (manifest). No QEMU gate was run under decision #497: this is exclusively a Switch 2 video_core archive replacement. No FTP was performed; console validation and two independent reviews of this integration remain pending. Build/check results do not establish Horizon rename behavior or power-loss atomicity.

Accepted archive evidence: origin/e2/t8b-cache-rename-sw2 6f0e7a95, docs/reports/t8b-cache-rename-sw2-20261124; raw /home/icasula/e2-cache-rename-sw2-v3. This report does not repeat or broaden those acceptance claims.

The full LLVM disassembly covers 50,896,602 lines. Zero matches for the established forbidden set (AXFLAG/XAFLAG, CNTVCT_EL0, GCSPR_EL0, TPIDR2_EL0 and MRS TPIDR_EL0). A broader keyword scan also reports two inherited libgcc SMSTOP hints; both are behind the immutable zero __aarch64_have_sme flag checked by the existing patcher. Each encoding appears once in both 03 and 04. Reapplying the existing five-instruction patch to the original ELF exactly reproduces the checked nx2 ELF. isa-audit.json preserves the two locations and this qualification. No new patch was added.
