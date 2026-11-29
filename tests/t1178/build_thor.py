"""Recompile only host C shims with Android resource root; preserve NRO and originals."""
from pathlib import Path
import json,subprocess,hashlib
R=Path(__file__).resolve().parents[2];O=R/'out/t1178/build-case';O.mkdir(parents=True,exist_ok=False)
prior=json.loads(Path('/home/icasula/e2-t1173-hle-indexed/out/t1173/gate/build.json').read_text());variants={}
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for label,v in prior['variants'].items():
 d=O/label;d.mkdir();old=Path(v['binary']).parent
 cc=[('-DME1_HOST_ROOT="/data/local/tmp/me1-bank/game/"' if x.startswith('-DME1_HOST_ROOT=') else x) for x in v['commands'][0]]
 source=(old/'sw_libc_shims.c').read_text()
 legacy=Path('/home/icasula/e1-t945-thor-paths/out/t945/delivery/sw_libc_shims.c').read_text()
 start=source.index('#define SH_PATH_MAX');end=source.index('/* ---- Fios2 files:',start)
 helper=legacy[legacy.index('#define SH_PATH_MAX'):legacy.index('/* ---- Fios2 files:')]
 source=source[:start]+helper+source[end:]
 (d/'sw_libc_shims.c').write_text(source)
 cmd=cc+['-c',str(d/'sw_libc_shims.c'),'-o',str(d/'sw_libc_shims.o')]
 with (d/'compile.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
 link=[str(d/'sw_libc_shims.o') if x==str(old/'sw_libc_shims.o') else x for x in v['commands'][1]]
 link[link.index('-o')+1]=str(d/'lift-host');link=[('-Wl,-Map='+str(d/'link.map')) if x.startswith('-Wl,-Map=') else x for x in link]
 with (d/'link.log').open('w') as f:subprocess.run(link,stdout=f,stderr=subprocess.STDOUT,check=True)
 unchanged={x:sha(x) for x in link if x.endswith(('.o','.a')) and x!=str(d/'sw_libc_shims.o')}
 variants[label]=dict(binary=str(d/'lift-host'),sha256=sha(d/'lift-host'),commands=[cmd,link],source_sha256=sha(d/'sw_libc_shims.c'),resolver_sha256=hashlib.sha256(helper.encode()).hexdigest(),unchanged_link_inputs=unchanged,delta='Host-only canonical spelling and runtime root resolver copied exactly from functional T945. No production/NRO code changed.')
 print(label,variants[label]['sha256'],flush=True)
(O/'build.json').write_text(json.dumps(dict(variants=variants,original_gate='/home/icasula/e2-t1173-hle-indexed/out/t1173/gate/build.json'),indent=2)+'\n')
