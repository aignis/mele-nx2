# Cross-architecture GCN/SPIR-V determinism probe

The probe uses the same captured PS, profile, runtime registers and guest-memory reads on PC and on Switch ABI under hosrun/QEMU. It compares the GCN, code address, profile, runtime, user data and full SPIR-V byte for byte. This is a directed test, not proof of determinism for all shaders or of Horizon execution.

Prerequisites local to this environment: Windows clang 23.1.5, CMake/Ninja, Vulkan SDK and MSVC; WSL devkitPro/devkitA64 15.2, libounce, libnx, qemu-aarch64-static and the locally adapted `/tmp/me1-hos-build/src/hosrun`. Input capture `out/jobdump/run-20261122-movie/flip_001.me1cap` SHA-256 `72ae200eeb4966901f6dba6cc060b5ab3a58713150ba1918e644bbad0d041e90`; extracted `out/movie-arch-compare/state.regs` SHA-256 `0cbe46de1277e4307352a3fa963f1bf21e33bd8708680afca0da8121e14bfd4f`. The capture and registers are local artifacts, not in Git. Paths below are the ones used; edit `run-switch.sh` when relocating them.

From worktree `V:/masseffect/me1-sw2/out/wt-e2-t2-scene-copy`, PowerShell:

```powershell
$cm='C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe'
& $cm -S third_party/shadps4_shader -B out/t3-pc -G Ninja '-DCMAKE_MAKE_PROGRAM=C:/Users/halco/miniconda3/Scripts/ninja.exe' '-DCMAKE_CXX_COMPILER=C:/Program Files/LLVM/bin/clang++.exe' '-DCMAKE_C_COMPILER=C:/Program Files/LLVM/bin/clang.exe' '-DCMAKE_RC_COMPILER=C:/Program Files/LLVM/bin/llvm-rc.exe' '-DCMAKE_MT=C:/Program Files/LLVM/bin/llvm-mt.exe' -DGCN_BUILD_MSL=OFF -DGCN_BUILD_TOOLS=OFF -DCMAKE_BUILD_TYPE=Release
& $cm --build out/t3-pc -j 4
$d='V:/masseffect/me1-sw2/out/e2-t3-compare'
New-Item -ItemType Directory -Force $d | Out-Null
Copy-Item V:/masseffect/me1-sw2/out/movie-arch-compare/state.regs $d/state.regs
& 'C:/Program Files/LLVM/bin/clang++.exe' -std=c++17 -O2 -fms-runtime-lib=dll -I third_party/shadps4_shader/include tests/sirit_determinism/pc_probe.cpp out/t3-pc/gcn_recompiler.lib -o $d/pc.exe
Push-Location $d
& ./pc.exe V:/masseffect/me1-sw2/out/jobdump/run-20261122-movie/flip_001.me1cap
Pop-Location
wsl -- bash -lc 'source /opt/devkitpro/devkita64.sh; export DEVKITPRO=/opt/devkitpro; make -C /mnt/v/masseffect/me1-sw2/out/wt-e2-t2-scene-copy/runtime/switch -f Makefile.gcnlib BUILD=/tmp/me1-e2-t3-switch BUILDID=/mnt/v/masseffect/me1-sw2/out/shadps4_shader-build -j4'
wsl -- bash /mnt/v/masseffect/me1-sw2/out/wt-e2-t2-scene-copy/tests/sirit_determinism/run-switch.sh
```

The BUILDID path is an existing generated header for this local test; it is not a complete provenance guarantee for a distributable archive. BUILD is isolated in `/tmp`, leaving existing `runtime/switch/build-gcnlib` archives untouched. For a clean repeat, use an empty BUILD directory or remove only this explicitly named temporary directory after verifying it. `run-switch.sh` links its own test NRO and verifies six input/output files using `cmp`.

Observed: GCN 172 bytes SHA-256 `b2d220f547fa3aad9700d30ac1a8e012d63f2e9c02dae18b1539afd57aa9c554`; output 1611 words, 12 OpCapability instructions. PC and AArch64 SHA-256 `b0e620e0c9bab4965df724a34a278a71b99d5765f4283782ad3651579f338309`. Without sequencing push-constant type and constant creation, sorting the sets alone left a byte difference at offset 2660 (zero based). Other shader paths can contain further unspecified argument evaluation order.
