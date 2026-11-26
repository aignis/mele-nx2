#!/usr/bin/env python3
from pathlib import Path
import subprocess,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t285';SYS=OUT/'sysroot';B=OUT/'glslang';B.mkdir(exist_ok=True)
toolchain=OUT/'toolchain.cmake'
toolchain.write_text(f"""set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR aarch64)
set(CMAKE_C_COMPILER /usr/bin/clang-19)
set(CMAKE_CXX_COMPILER /usr/bin/clang++-19)
set(CMAKE_C_COMPILER_TARGET aarch64-linux-gnu)
set(CMAKE_CXX_COMPILER_TARGET aarch64-linux-gnu)
set(CMAKE_SYSROOT {SYS})
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
set(CMAKE_CXX_FLAGS_INIT \"-nostdinc++ -isystem {SYS}/usr/lib/llvm-19/include/c++/v1 -stdlib=libc++\")
""")
commands=[['cmake','-S','/home/icasula/e3-t5-f952-20261123/upstream/externals/glslang','-B',str(B),'-G','Ninja','-DCMAKE_TOOLCHAIN_FILE='+str(toolchain),'-DCMAKE_BUILD_TYPE=Release','-DENABLE_GLSLANG_BINARIES=OFF','-DENABLE_OPT=OFF','-DENABLE_SPVREMAPPER=OFF','-DBUILD_TESTING=OFF','-DENABLE_CTEST=OFF','-DENABLE_HLSL=OFF'],['cmake','--build',str(B),'-j3']]
for i,cmd in enumerate(commands):
 with (B/f'step-{i}.log').open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 print(i,r.returncode,flush=True)
 if r.returncode:raise SystemExit(r.returncode)
