from pathlib import Path
import subprocess,hashlib,json
O=Path('/mnt/v/masseffect/me1-sw2/out/t2642');src=O/'tests/differential.cpp';binary=O/'tests/differential-arm';inc=Path('/mnt/v/masseffect/me1-sw2/out/t2632/work/source/renderer/base133/base')
H=Path('/mnt/v/masseffect/me1-sw2/out/t2611/cross/extracted/usr/aarch64-linux-gnu/include/c++/13')
cmd=['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-O1','-nostdinc++','-isystem',str(H),'-isystem',str(H/'aarch64-linux-gnu'),'-isystem','/usr/aarch64-linux-gnu/include','-I'+str(inc),'-c',str(src),'-o',str(binary)+'.o']
link=['aarch64-linux-gnu-gcc',str(binary)+'.o','/usr/aarch64-linux-gnu/lib/libstdc++.so.6','-lm','-o',str(binary)]
with (O/'tests/qemu-compile.log').open('w')as f:
 for c in [cmd,link]:subprocess.run(c,stdout=f,stderr=subprocess.STDOUT,check=True)
p=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',binary],capture_output=True,text=True,timeout=90);(O/'tests/qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(O/'tests/qemu.json').write_text(json.dumps(dict(status='PASS_R3_DIFFERENTIAL_QEMU_ARM64',command=cmd,binary_sha256=sha(binary),source_sha256=sha(src),limits='Exact prep loops/callback spies and counters; not Vulkan/PM4 graphics acceptance'),indent=2)+'\n');print('PASS_R3_DIFFERENTIAL_QEMU_ARM64')
