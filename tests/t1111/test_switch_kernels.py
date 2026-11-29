"""Execute the exact Switch-compiled core/assembly objects with Linux I/O on Thor."""
from pathlib import Path
import argparse,subprocess,shutil,json,hashlib
R=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--build',required=True);a=p.parse_args();B=Path(a.build).resolve();O=B.with_name(B.name+'-switch-kernels');O.mkdir(exist_ok=False)
D=O/'objects/linux';D.mkdir(parents=True);S=B/'objects/switch'
objects=[B/'objects/linux/main.o',B/'objects/linux/probe.o']+[S/(v+'_'+n+'.o') for v in ['v','f'] for n in ['core','replay','adapter']]
command=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdlib++','-static']+[str(p) for p in objects]+['-o',str(D/'t1111-probe.elf')]
subprocess.run(command,check=True);shutil.copytree(B/'romfs',O/'romfs')
for n in ['data-manifest.json','build.json']:shutil.copyfile(B/n,O/n)
(O/'switch-objects.json').write_text(json.dumps(dict(command=command,objects={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in objects},scope='Exact six Switch kernel/adapter objects. Linux I/O only; not a physical Switch NRO.'),indent=2))
subprocess.run(['python3',str(R/'tests/t1111/test.py'),'--build',str(O),'--thor'],check=True)
