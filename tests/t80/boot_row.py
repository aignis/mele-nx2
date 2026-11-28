"""Re-link existing full-guest bank with the exact75b defines on both objects.
No NRO, source mutation, or instrumentation is added. Run with a fresh --out.
"""
from pathlib import Path
import argparse,json,shlex,subprocess,hashlib
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--slow',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
base=Path('/home/icasula/e2-t80-nro80/out/t80/qemu-build')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=json.loads((base/'build.json').read_text())
for row in manifest['objects']:assert sha(row['path'])==row['sha256'],row['path']
commands=[]
r=Path(__file__).resolve().parents[2]
patched=(base/'build/sw_dispatch_guest.S').read_text()
needle='    stp x3,x17,[sp,#16]'
assert patched.count(needle)==1
patched=patched.replace(needle,needle+'\n#ifdef LIFT_INDIRECT_FORCE_SLOW\n    b .Lcache_miss\\@\n#endif')
(a.out/'dispatch.S').write_text(patched)
for line in (base/'host-build.log').read_text().splitlines():
 if line.startswith('aarch64-linux-gnu-gcc ') and any(line.endswith('/'+n) for n in ['dispatch_gen.o','dispatch_guest.o']):
  cmd=shlex.split(line);name=Path(cmd[-1]).name;cmd[-1]=str(a.out/name);
  if name=='dispatch_guest.o':cmd[cmd.index('-c')+1]=str(a.out/'dispatch.S')
  cmd.insert(1,'-DLIFT_INDIRECT_ROW_CACHE');
  if a.slow and name=='dispatch_guest.o':cmd.insert(1,'-DLIFT_INDIRECT_FORCE_SLOW')
  commands.append(cmd)
assert len(commands)==2
link=next(x['command'] for x in json.loads((base/'commands.json').read_text()) if x['name']=='seeded-link')
exe=a.out/'guest-row';link[link.index('-o')+1]=str(exe)
link=[str(a.out/Path(x).name) if Path(x).name in ['dispatch_gen.o','dispatch_guest.o'] else ('-Wl,-Map='+str(a.out/'link.map') if x.startswith('-Wl,-Map=') else x) for x in link]
commands.append(link)
for i,cmd in enumerate(commands):
 with (a.out/(str(i)+'.log')).open('w') as f:x=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 assert x.returncode==0,(i,x.returncode)
(a.out/'commands.json').write_text(json.dumps(commands,indent=2))
manifest['indirect_fast_disabled']=a.slow
manifest.update(binary=str(exe),binary_sha256=sha(exe),scope='80 full guest with75b row cache on both Linux objects; VC mock, no Horizon or NVK')
manifest['objects']=[dict(path=str(a.out/Path(x['path']).name),sha256=sha(a.out/Path(x['path']).name)) if Path(x['path']).name in ['dispatch_gen.o','dispatch_guest.o'] else x for x in manifest['objects']]
(a.out/'build.json').write_text(json.dumps(manifest,indent=2));print('ROW_BUILD_PASS',flush=True)
