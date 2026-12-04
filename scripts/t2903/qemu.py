"""Cross-compile the exact native bank sources and repeat under QEMU ARM64.
Uses existing target libstdc++ shared ABI with host GCC13 C++ headers (LP64).
Hashes every actual source/library and retains the command/toolchain evidence.
"""
from pathlib import Path
import subprocess,hashlib,json,time,sys
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
root=Path(sys.argv[1]);out=root/'arm64';out.mkdir(exist_ok=True)
native=json.loads((root/'native/receipt.json').read_text());sources=native['compiled_inputs']
for n,h in sources.items():assert sha(n)==h,n
build=Path(next(n for n in sources if n.endswith('/tree.cpp'))).parent
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-O2','-fno-strict-aliasing','-fno-exceptions','-fno-rtti','-nostdinc++','-isystem','/usr/include/c++/13','-isystem','/usr/include/x86_64-linux-gnu/c++/13','-nostdlib++','-I'+str(build)]
commands=[cc+['-Dtree_step=reference_step','-c',str(build/'tree.cpp'),'-o',str(out/'reference.o')],cc+[str(build/'bank.cpp'),str(build/'candidate.cpp'),str(out/'reference.o'),'/usr/aarch64-linux-gnu/lib/libstdc++.so.6','-o',str(out/'comparison.elf')]]
for i,cmd in enumerate(commands):
 r=subprocess.run(cmd,capture_output=True,text=True);(out/f'build-{i}.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
cmd=['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(out/'comparison.elf')];start=time.monotonic()
r=subprocess.run(cmd,capture_output=True,text=True,timeout=300);(out/'run.log').write_text(r.stdout+r.stderr)
for n,h in sources.items():assert sha(n)==h,n
record=dict(task='T2903',native_commit=native['commit'],sources=sources,commands=commands,run_command=cmd,toolchain=subprocess.check_output([cc[0],'--version'],text=True),target_libstdcpp_sha256=sha('/usr/aarch64-linux-gnu/lib/libstdc++.so.6'),elf_sha256=sha(out/'comparison.elf'),reference_object_sha256=sha(out/'reference.o'),result=r.stdout+r.stderr,returncode=r.returncode,seconds=time.monotonic()-start)
(out/'receipt.json').write_text(json.dumps(record,indent=2)+'\n');print(record['result']);assert r.returncode==0;assert record['result']==native['result']
