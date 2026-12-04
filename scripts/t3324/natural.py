"""Relink the already compiled real producer objects without OS wrappers."""
import subprocess,time,json,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3324/producer';B=Path('/tmp/me1-build/t3324/producer');d=O/('natural-complete-'+str(time.time_ns()));d.mkdir()
objects=[B/(str(i)+'.o')for i in range(10)];source_receipt=json.loads((O/'sources.json').read_text())
cmd=['aarch64-linux-gnu-gcc','-pthread',*[str(p)for p in objects],'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm','-o',str(B/'natural.elf')];subprocess.run(cmd,check=True)
run=['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(B/'natural.elf'),'complete'];p=subprocess.run(run,cwd=d,capture_output=True,text=True,timeout=30);(d/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
(d/'provenance.json').write_text(json.dumps(dict(command=cmd,run=run,sources=source_receipt,objects={str(x):hashlib.sha256(x.read_bytes()).hexdigest()for x in objects},scope='Identical compiled writers and scene/event fixture, no clock_gettime link wrapping; all CPU and wall queries use the emulated Linux OS.'),indent=2));print('PASS natural producer',d)
