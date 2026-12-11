# Switch2 glslang TLS ABI correction from13433aad

Deliverable: dist/libshadps4_videocore_sw2.a,259834500 bytes.
SHA25626fa1bee477746d2351034051f23dfe7f06f588ddf592d59211e869f2a5e8af3.
Worktree out/wt-e3-t8b-tlsfix; release backend.cpp unchanged from13433aad.
No video_core/upstream/integration/me1/old worktree modifications or FTP.

Complete archive audit (185 members, all executable sections disassembled):
- Before c1a5eb18...:2 mrs tpidr_el0, both PoolAlloc.o from glslang/libglslang.a,
  GetThreadPoolAllocator and SetThreadPoolAllocator. No other dependency affected.
- After26fa1bee...:0 hardware TLS reads;0 axflag,xaflag,cntvct_el0,gcspr_el0,
  tpidr2_el0. Member count185 preserved.
- Final merged archive Get/Set both carry AArch64 call relocations to
  __aarch64_read_tp; disassembly with relocations saved. No source-level proxy.
- Whole-archive real link bank PASS,nm -u empty,6 ABI functions. The archive itself
  has316 normal SDK external references resolved by the bank; not claimed empty.

Root cause: passing CMAKE_CXX_FLAGS on the command line replaced platform defaults.
The corrected glslang recipe sets NO CMAKE_CXX_FLAGS. All46 generated compilation
commands pass the explicit gate requiring -mtp=soft,-ftls-model=local-exec,
-mcpu=cortex-a78c+crypto,-D__SWITCH__ and -D__SWITCH2__. Compiler source is unchanged;
ENABLE_OPT/HLSL remain OFF. No ad-hoc header/TLS patch or instruction rewriting.
All117 validated renderer/recompiler/SRT objects and auxiliary/support objects
are reused with their existing hash gates; only glslang and backend/link-bank
packaging are rebuilt. Backend bytes/semantics are unchanged from accepted nodrain.

Reproduce inside WSL Ubuntu,building only on ext4:
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8b-tlsfix/scripts/t8_build_glslang.py
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8b-tlsfix/scripts/t8b_build_library.py
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8b-tlsfix/scripts/t8b_inventory.py
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8b-tlsfix/scripts/t8b_export.py
Preserve/version prior build directories before reproduction; no blind deletion.
Root ~/e3-t8b-tlsfix-20261123/glslang;archive/bank root
~/e3-t8b-tlsfix-library-20261123. Packaging now runs the mandatory clean-TLS audit;
export refuses a missing/nonclean audit or archive SHA mismatch.

Audit tool prefers llvm-objdump-19 (all members,positive control detects old2 TLS
reads). GNU objdump full-archive scans were stopped after several minutes without
completion;only our own two scans were stopped. GNU objdump still provided the
individual pool accessor inspection;LLVM relocation inspection verifies final.a.

Evidence:out/e3-t8b-tlsfix-library-20261123/{before.json,after.json,tls-audit.json,
fixed-pool-tls.txt,final-archive-pool-tls.txt,glslang-abi-flags-audit.json,
glslang-compile_commands.json,summary.json,commands.json,bank-undefined.log,...}.
Earlier source archive remains c1a5eb18d01b7c2f58b963b1a59083c9b2249d96e76b39b4addd2d84414b630e.
No optional diagnostic driver rebuilt: priority is E2's official NRO relink.
This fixes the demonstrated TLS ABI defect;Switch execution must still verify
that Vulkan::Compile now completes. No hardware result is claimed here.
