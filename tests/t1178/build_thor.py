"""Recompile only host C shims with Android resource root; preserve NRO and originals."""
from pathlib import Path
import json,subprocess,hashlib
R=Path(__file__).resolve().parents[2];O=R/'out/t1178/build';O.mkdir(parents=True,exist_ok=False)
prior=json.loads(Path('/home/icasula/e2-t1173-hle-indexed/out/t1173/gate/build.json').read_text());variants={}
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for label,v in prior['variants'].items():
 d=O/label;d.mkdir();old=Path(v['binary']).parent
 cc=[('-DME1_HOST_ROOT="/data/local/tmp/me1-bank/game/"' if x.startswith('-DME1_HOST_ROOT=') else x) for x in v['commands'][0]]
 cmd=cc+['-c',str(old/'sw_libc_shims.c'),'-o',str(d/'sw_libc_shims.o')]
 with (d/'compile.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
 link=[str(d/'sw_libc_shims.o') if x==str(old/'sw_libc_shims.o') else x for x in v['commands'][1]]
 link[link.index('-o')+1]=str(d/'lift-host');link=[('-Wl,-Map='+str(d/'link.map')) if x.startswith('-Wl,-Map=') else x for x in link]
 with (d/'link.log').open('w') as f:subprocess.run(link,stdout=f,stderr=subprocess.STDOUT,check=True)
 unchanged={x:sha(x) for x in link if x.endswith(('.o','.a')) and x!=str(d/'sw_libc_shims.o')}
 variants[label]=dict(binary=str(d/'lift-host'),sha256=sha(d/'lift-host'),commands=[cmd,link],source_sha256=sha(old/'sw_libc_shims.c'),unchanged_link_inputs=unchanged,delta='Only ME1_HOST_ROOT compile definition changed from QEMU-host path to Android game root.')
 print(label,variants[label]['sha256'],flush=True)
(O/'build.json').write_text(json.dumps(dict(variants=variants,original_gate='/home/icasula/e2-t1173-hle-indexed/out/t1173/gate/build.json'),indent=2)+'\n')
