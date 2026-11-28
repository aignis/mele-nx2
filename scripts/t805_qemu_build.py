#!/usr/bin/env python3
# Rebuild the candidate dispatch in the preserved B1 VC-mock host bank.
from pathlib import Path
import json,subprocess,shlex,hashlib
r=Path(__file__).resolve().parents[1];q=r/'out/t805/qemu-build';q.mkdir(parents=True,exist_ok=True)
base=Path('/home/icasula/e2-integration-me1/out/t579-qemu/bench')
commands=[shlex.split(l) for l in (base/'build.log').read_text().splitlines() if l.startswith('aarch64-linux-gnu-gcc ') and ' -c ' in l]
(q/'sw_dispatch_guest.S').write_text((r/'runtime/bare/dispatch_guest.S').read_text())
(q/'dispatch_gen_patched.c').write_text(subprocess.check_output(['python3',str(r/'scripts/patch_dispatch_counter.py')],input=(r/'out/lift-gen/dispatch_gen.c').read_text(),text=True))
with (q/'reproduce.log').open('w') as log:
 for name,src in [('dispatch_guest.o','sw_dispatch_guest.S'),('dispatch_gen.o','dispatch_gen_patched.c')]:
  cmd=next(c[:] for c in commands if Path(c[-1]).name==name)
  cmd[cmd.index('-c')+1]=str(q/src);cmd[cmd.index('-o')+1]=str(q/name)
  cmd[1:1]=['-I'+str(r/'runtime/bare'),'-DLIFT_INDIRECT_ROW_CACHE','-DLIFT_INDIRECT_STATS']
  subprocess.run(cmd,stdout=log,stderr=log,check=True)
 link=json.loads(Path('/home/icasula/e2-t57-nro57-resource-diag/out/t628/qemu-link.json').read_text())
 for i,x in enumerate(link):
  if Path(x).name in ['dispatch_guest.o','dispatch_gen.o']:link[i]=str(q/Path(x).name)
  if x.startswith('-Wl,-Map='):link[i]='-Wl,-Map='+str(q/'qemu.map')
 link[link.index('-o')+1]=str(q/'lift-host75')
 subprocess.run(link,stdout=log,stderr=log,check=True)
d=json.loads(Path('/home/icasula/e2-t57-nro57-resource-diag/out/t628/gate-build.json').read_text())
d.update(binary=str(q/'lift-host75'),binary_sha256=hashlib.sha256((q/'lift-host75').read_bytes()).hexdigest(),source_revision='65fc9087',scope='B1 VC mock plus production candidate75 lookup/dispatch. Host me1_diag_block provider; no Switch syscall/audio/physical validation.')
(q/'gate-build.json').write_text(json.dumps(d,indent=2))
# Run tests/t344_nro33/qemu_first_flips.py with this gate-build.json and a new --out.
