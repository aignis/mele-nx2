"""Fresh ARM execution of hash-bound E1 coherent port bank; host banks not repeated."""
from pathlib import Path
import hashlib,json,subprocess,tarfile,io
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2513-qemu';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t2513/qemu');B.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
e=json.loads((R/'out/t2512/bank/candidate-bank.json').read_text());source=R/'out/t2512/bank/candidate-bank.cpp';assert sha(source)==e['generated_sha256']
data=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'archive','50623881','renderer/base133/layers/01'])
with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(B,filter='data')
tool=Path('/tmp/me1-build/t2495/toolchain');tool.mkdir(parents=True,exist_ok=True)
if not (tool/'extracted/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu/bits/c++config.h').exists():subprocess.run(['dpkg-deb','-x',str(R/'out/t2495-compose22/libstdc++-13-dev-arm64-cross.deb'),str(tool/'extracted')],check=True)
cmd=['clang++-19','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-isystem',str(tool/'extracted/usr/aarch64-linux-gnu/include/c++/13'),'-isystem',str(tool/'extracted/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu'),'-L'+str(tool/'extracted/usr/lib/gcc-cross/aarch64-linux-gnu/13'),'-std=c++23','-O1','-g','-pthread','-static','-I'+str(B/'renderer/base133/layers/01'),str(source),'-o',str(B/'candidate')]
rows=[]
for i,c in enumerate([cmd,['qemu-aarch64-static','-cpu','max',str(B/'candidate')]]):
 p=subprocess.run(c,capture_output=True,text=True,timeout=120);(O/f'qemu-{i}.log').write_text(p.stdout+p.stderr);print(i,p.returncode,p.stdout[-1600:],p.stderr[-1000:],flush=True);rows.append(dict(command=c,returncode=p.returncode))
 if p.returncode:break
(O/'qemu.json').write_text(json.dumps(dict(task='T2513',status='PASS_ARM_FUNCTIONAL' if all(x['returncode']==0 for x in rows) else 'FAIL',source_sha256=sha(source),source_commit='95431899835598c59971965508e6de8ea5ff1223',headers_commit='506238816c9fae32768354fa0b1a5591f562cff0',fixture_modified=False,commands=rows,binary_sha256=sha(B/'candidate') if (B/'candidate').exists() else None,limits=['Controlled PM4/Vulkan tail; no physical renderer or performance claim']),indent=2)+'\n')
raise SystemExit(0 if all(x['returncode']==0 for x in rows) else 1)
