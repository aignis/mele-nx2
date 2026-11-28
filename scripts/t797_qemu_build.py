#!/usr/bin/env python3
from pathlib import Path
import json,subprocess,hashlib
r=Path(__file__).resolve().parents[1];q=r/'out/t797/qemu-build';q.mkdir(parents=True,exist_ok=True)
byname={Path(p).name:p for p in Path('/home/icasula/e1-t796-pf/out/t796/switch-corpus.rsp').read_text().splitlines()}
link=json.loads(Path('/home/icasula/e2-t57-nro57-resource-diag/out/t628/qemu-link.json').read_text());count=0
for i,x in enumerate(link):
 if Path(x).name in byname:link[i]=byname[Path(x).name];count+=1
 if x.startswith('-Wl,-Map='):link[i]='-Wl,-Map='+str(q/'qemu.map')
assert count==466
link[link.index('-o')+1]=str(q/'lift-host74')
(q/'command.json').write_text(json.dumps(link,indent=2))
with (q/'build.log').open('w') as f:subprocess.run(link,stdout=f,stderr=f,check=True)
d=json.loads(Path('/home/icasula/e2-t57-nro57-resource-diag/out/t628/gate-build.json').read_text())
d.update(binary=str(q/'lift-host74'),binary_sha256=hashlib.sha256((q/'lift-host74').read_bytes()).hexdigest(),source_revision='d314d045',scope='B1 VC mock runtime plus all466 exact PF response objects;not physical Switch audio/syscall validation.')
(q/'gate-build.json').write_text(json.dumps(d,indent=2))
