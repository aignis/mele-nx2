"""ARM64 execution of both exact extracted UploadCopies bodies; no Vulkan device."""
from pathlib import Path
import subprocess,json,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/t2557');W=Path('/tmp/me1-build/t2557-qemu');W.mkdir(parents=True,exist_ok=True)
H=Path('/tmp/me1-build/t2538-cross/extracted/usr/aarch64-linux-gnu/include/c++/13')
if not H.exists():
 cross=Path('/tmp/me1-build/t2557-cross');cross.mkdir(parents=True,exist_ok=True)
 subprocess.run(['apt-get','download','libstdc++-13-dev-arm64-cross'],cwd=cross,check=True,capture_output=True)
 packages=list(cross.glob('*.deb'));assert len(packages)==1
 subprocess.run(['dpkg-deb','-x',str(packages[0]),str(cross/'extracted')],check=True)
 H=cross/'extracted/usr/aarch64-linux-gnu/include/c++/13'

result=json.loads((O/'result.json').read_text());commit=result['source_commit'];rows=[]
for name in ['t2557_upload_hooks.h','t2552_consume_hooks.h']:(W/name).write_bytes(subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show',commit+':renderer/base133/layers/01/'+name]))
for branch in ['switch','host']:
 src=W/f'{branch}.cpp';src.write_bytes((O/f'{branch}-bank.cpp').read_bytes());obj=W/f'{branch}.o';exe=W/branch
 commands=[['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-O1','-g','-pthread','-DT8_DIRTY_SCANNER_TEST','-nostdinc++','-isystem',str(H),'-isystem',str(H/'aarch64-linux-gnu'),'-isystem','/usr/aarch64-linux-gnu/include','-I'+str(W),'-c',str(src),'-o',str(obj)],['aarch64-linux-gnu-gcc','-pthread',str(obj),'/usr/aarch64-linux-gnu/lib/libstdc++.so.6','-lm','-o',str(exe)],['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(exe)]]
 for i,cmd in enumerate(commands):
  p=subprocess.run(cmd,capture_output=True,text=True,timeout=90);(O/f'{branch}-arm64-{i}.log').write_text(p.stdout+p.stderr);print(branch,i,p.returncode,(p.stdout+p.stderr)[-1000:],flush=True);rows.append(dict(branch=branch,command=cmd,returncode=p.returncode));assert not p.returncode
 (O/f'{branch}-arm64').write_bytes(exe.read_bytes())
(O/'qemu.json').write_text(json.dumps(dict(status='PASS_QEMU_ARM64',source_commit=commit,commands=rows,limits=result['limits']),indent=2))
