# Windows GCN recompiler from Bink bank 88f51d41

The already built local artifact for E3 is `C:\Users\halco\e2-gcn-windows-20261124\build\gcn_recompiler.lib`: 7,845,038 bytes, SHA-256 `447bbe9247a615a9066a40df4e3289194bbb23928a8ffb5494e1984742beae4d`, 100 COFF members. It was compiled from the bank's `oracle-src` using the existing `gcn_recompiler` CMake target. Its 511 pinned files exactly match `fixed-511-hashes.json`; `input-hashes.json` records the 574-file source copy before and after the build. The original Linux bank library remains SHA-256 `1e06935a20fe7bf42ea9b204e24e5c97fffb202664406fd06a27d6b2fd848015`.

`manifest.json`, `compile_commands.json`, `toolchain.log` and `smoke.log` record the actual build: Clang/llvm-ar 23.1.5 targeting x86_64-pc-windows-msvc; MSVC toolset 14.44.35207, Windows SDK 10.0.26100.0, CMake 4.4.5, Ninja 1.13.0. Effective translation flags include `-O2 -DNDEBUG -std=c++23`, MSVC dynamic CRT, and `-fvisibility=hidden`. The CMake cache lists its default `-O3`, but the project's Release setting overrides it; `compile_commands.json` is the actual per-file evidence. `GCN_BUILD_MSL=OFF` and `GCN_BUILD_TOOLS=OFF`.

To reproduce with installed tools in a Windows command prompt, set the following environment variables to local paths. Use a fresh output directory outside the source tree; do not target the preserved artifact directory.

```bat
set "GCN_SOURCE=C:\path\to\verified\oracle-src"
set "GCN_OUT=C:\path\to\new\gcn-build"
set "GCN_CMAKE=C:\path\to\cmake.exe"
set "GCN_NINJA=C:\path\to\ninja.exe"
set "GCN_CLANG=C:\path\to\clang.exe"
set "GCN_CLANGXX=C:\path\to\clang++.exe"
set "GCN_VCVARS=C:\path\to\VC\Auxiliary\Build\vcvars64.bat"
call configure.bat
call build.bat
call smoke.bat
```

Run the commands from this report directory. Configure verifies all 511 pinned entries and all 574 copied files, rejects an output inside the source, and points the optional SPIRV-Cross lookup at an absent path. It generates `compile_commands.json`; build only targets the static library. Smoke compiles and links `smoke.c` and translates a tiny compute shader, checking SPIR-V magic and size without opening a GPU. The recorded original smoke produced 656 words and PASS. Toolchain changes, paths, timestamps or archive metadata can prevent byte-identical rebuilds; compare the local artifact hash above separately rather than assuming reproducible bytes.

These parametrized scripts and the negative output-directory guard were inspected and the source identity check was executed; no second build was performed for this closure. No SDK, prebuilt library, binary, GPU run, translator edit, integration change or NRO is included in this branch.
