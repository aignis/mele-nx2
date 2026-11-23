# T7b/T7c verification

Windows replay build used `scripts/build-me1-replay.ps1 -GcnLib <isolated-lib>`; the isolated library was copied from `V:/masseffect/me1-sw2/out/shadps4_shader-build/gcn_recompiler.lib`, with `gcn_recompiler.cpp.obj` rebuilt from this tree and replaced using `llvm-ar r`. It is a test fixture, not proof of the provenance of the remaining archive members.

Set `ME1_PIPELINE_CACHE_PATH` to an isolated path, then run `out/me1-replay/me1_replay.exe --job-test V:/masseffect/me1-sw2/out/gnm/frame.me1cap` twice. On the tested Vulkan device the first run wrote 57002 bytes; the second reported `PIPELINE_CACHE loaded=56906`. Both jobs created two graphics pipelines and both frames matched `b44e7e0b76cbf4493494ebbc9b7ea5226bfc90217df46c05c0cd7f139f71c86b`. The executable emitted its 64-character `REPLAY_GCN_BUILD_ID`. A further run with `ME1_REPLAY_DIAG=0` passed without `GFX_PIPELINES` lines. The numbers are device-specific.

`python tests/e2_t7bc/test_real_cache.py <path-to-real-cache>` extracts the production cache reader, compiles it against the Windows Vulkan SDK, and tests the real saved bytes: valid input and mutations of magic, driver, build ID, and Vulkan header. The cache file is not modified.

In WSL, from `runtime/switch`, run `DEVKITPRO=/opt/devkitpro make -f Makefile.gcnlib -j2`, then `touch ../../third_party/shadps4_shader/src/api/gcn_msl.h` and repeat the make command. The observed incremental rebuild compiled `gcn_msl.cpp`, `gcn_rectlist.cpp`, `gcn_recompiler.cpp` and `gcn_shader_cache.cpp`, then rebuilt the archive; the generated ID was unchanged. A third make compiled nothing. `aarch64-none-elf-nm` confirms the exported `gcn_recompiler_build_id` symbol.

For `GFX=1`, `make -f Makefile.runtime-lift -qp GFX=1` shows the outer build target depends on `gcnlib`; the inner make database shows the ELF depends on `build-gcnlib/libgcn_recompiler.a`. This inspection did not link an NRO; the isolated checkout lacks generated corpus inputs, so the inner database reports missing `out/lift-gen/dispatch_gen.c`.
