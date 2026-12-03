"""ARM QEMU execution of E1 hash-bound directed candidate, without host test reruns."""
from pathlib import Path
import subprocess,json,hashlib,tarfile,io
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2495-compose22';B=Path('/tmp/me1-build/t2495/qemu');B.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
e=json.loads((W/'metadata/tasks/T2486/candidate-evidence.json').read_text());source=R/'out/t2486/candidate-bank.cpp';assert sha(source)==e['files']['candidate-bank.cpp']['sha256']
data=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'archive','1c0a009c','renderer/base133/layers/01'])
with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(B,filter='data')
cmd=['clang++-19','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-isystem',str(B.parent/'toolchain/extracted/usr/aarch64-linux-gnu/include/c++/13'),'-isystem',str(B.parent/'toolchain/extracted/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu'),'-L'+str(B.parent/'toolchain/extracted/usr/lib/gcc-cross/aarch64-linux-gnu/13'),'-DT2217_TRACE=1','-std=c++23','-O1','-g','-pthread','-static','-I'+str(B/'renderer/base133/layers/01'),str(source),'-o',str(B/'candidate')]
rows=[]
for i,c in enumerate([cmd,['qemu-aarch64-static','-cpu','max',str(B/'candidate')]]):
 p=subprocess.run(c,capture_output=True,text=True,timeout=120);(O/f'qemu-{i}.log').write_text(p.stdout+p.stderr);print(i,p.returncode,p.stdout[-2500:],p.stderr[-2000:] if p.returncode else '',flush=True);rows.append(dict(command=c,returncode=p.returncode));assert p.returncode==0
(O/'qemu.json').write_text(json.dumps(dict(task='T2495',status='PASS_ARM_QEMU_DIRECTED_CANDIDATE',commands=rows,source_sha256=sha(source),binary_sha256=sha(B/'candidate'),limits=['Real FIFO/capture/publication/worker and present prefix, controlled PM4; no Vulkan output or full-game QEMU claim','E1 host sanitizer banks not rerun; this is fresh ARM execution','No timing/performance inference, no GPU resource/indirect full-parser coverage']),indent=2)+'\n')
