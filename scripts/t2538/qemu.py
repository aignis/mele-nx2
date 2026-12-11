"""Run the complete controlled CP bank in ARM64 QEMU with genuine cross STL.
Cross C++ headers are extracted under /tmp, without installing system packages.
"""
from pathlib import Path
import subprocess,json,hashlib
W=Path('/tmp/me1-build/t2538-bank');O=Path('/mnt/v/masseffect/me1-sw2/out/t2538/bank');R=W/'source';H=Path('/tmp/me1-build/t2538-cross/extracted/usr/aarch64-linux-gnu/include/c++/13')
if not H.exists():
 cross=Path('/tmp/me1-build/t2538-cross');cross.mkdir(parents=True,exist_ok=True)
 subprocess.run(['apt-get','download','libstdc++-13-dev-arm64-cross'],cwd=cross,check=True,capture_output=True)
 packages=list(cross.glob('libstdc++-13-dev-arm64-cross*.deb'));assert len(packages)==1
 subprocess.run(['dpkg-deb','-x',str(packages[0]),str(cross/'extracted')],check=True)
W.mkdir(parents=True,exist_ok=True);(W/'bank.cpp').write_bytes((O/'bank.cpp').read_bytes())
include=R/'renderer/base133/layers/01';include.mkdir(parents=True,exist_ok=True)
commit=json.loads((O.parent/'recipe.json').read_text())['source_commit']
for name in ['t2538_indirect_owner.h','t2004_owned_submit.h','lift_videocore_abi.h','t8_invalidation_queue.h']:
 (include/name).write_bytes(subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show',commit+':renderer/base133/layers/01/'+name]))

cmd=['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-O1','-g','-pthread','-nostdinc++','-isystem',str(H),'-isystem',str(H/'aarch64-linux-gnu'),'-isystem','/usr/aarch64-linux-gnu/include','-I'+str(R/'renderer/base133/layers/01'),'-c',str(W/'bank.cpp'),'-o',str(W/'bank-arm64.o')]
commands=[cmd,['aarch64-linux-gnu-gcc','-pthread',str(W/'bank-arm64.o'),'/usr/aarch64-linux-gnu/lib/libstdc++.so.6','-lm','-o',str(W/'bank-arm64')],['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(W/'bank-arm64')]]
rows=[]
for i,c in enumerate(commands):
 p=subprocess.run(c,capture_output=True,text=True,timeout=120);(O/f'arm64-{i}.log').write_text(p.stdout+p.stderr);print(i,p.returncode,p.stdout,p.stderr[-2000:] if p.returncode else '',flush=True);rows.append(dict(command=c,returncode=p.returncode));assert p.returncode==0
(O/'bank-arm64').write_bytes((W/'bank-arm64').read_bytes())
(O/'qemu.json').write_text(json.dumps(dict(status='PASS_QEMU_ARM64_CONTROLLED_CP',source_commit=commit,commands=rows,bank_sha256=hashlib.sha256((W/'bank.cpp').read_bytes()).hexdigest(),elf_sha256=hashlib.sha256((W/'bank-arm64').read_bytes()).hexdigest(),headers_package=[dict(name=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in Path('/tmp/me1-build/t2538-cross').glob('*.deb')],limits=['Same complete controlled PM4 bank as host; no Vulkan/console equivalence claim']),indent=2))
