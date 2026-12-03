from pathlib import Path
import subprocess,json,hashlib,tarfile,io
O=Path('/mnt/v/masseffect/me1-sw2/out/t2611');W=O/'tests';C=O/'cross';C.mkdir(exist_ok=True)
if not list(C.glob('*.deb')): subprocess.run(['apt-get','download','libstdc++-13-dev-arm64-cross'],cwd=C,check=True,capture_output=True)
p=list(C.glob('*.deb'));assert len(p)==1;
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['dpkg-deb','--fsys-tarfile',str(p[0])]))) as t:
 t.extractall(C/'extracted',members=[m for m in t.getmembers() if m.isfile() and 'include/c++/' in m.name],filter='data')
H=C/'extracted/usr/aarch64-linux-gnu/include/c++/13';R=O/'work/source'
s=(W/'bank.cpp').read_text().replace('  // Growth crosses','  assert(pool.HighWater()==n && pool.Limit()==cap);\n  // Growth crosses');(W/'arm.cpp').write_text(s)
commands=[['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-O1','-nostdinc++','-isystem',str(H),'-isystem',str(H/'aarch64-linux-gnu'),'-isystem','/usr/aarch64-linux-gnu/include','-I'+str(W),'-I'+str(R/'renderer/base133/base'),'-c',str(W/'arm.cpp'),'-o',str(W/'arm.o')],['aarch64-linux-gnu-gcc',str(W/'arm.o'),'/usr/aarch64-linux-gnu/lib/libstdc++.so.6','-lm','-o',str(W/'arm')],['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(W/'arm')]]
rows=[]
for i,c in enumerate(commands):
 p=subprocess.run(c,capture_output=True,text=True,timeout=180);(W/f'arm-{i}.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;rows.append(dict(command=c,returncode=p.returncode,output=p.stdout))
(O/'r1-qemu.json').write_text(json.dumps(dict(status='PASS_R1_ARM64_QEMU',commands=rows,source_commit='32bd8a09',source_sha256=hashlib.sha256((W/'arm.cpp').read_bytes()).hexdigest(),limits=['Real pool/LRU headers with assertion overlay; no Vulkan device.']),indent=2)+'\n');print(rows[-1]['output'])
