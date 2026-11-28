#!/usr/bin/env python3
# Rebuild the candidate dispatch in the preserved B1 VC-mock host bank.
from pathlib import Path
import json,subprocess,shlex,hashlib
r=Path(__file__).resolve().parents[1];q=r/'out/t821/qemu-build';q.mkdir(parents=True,exist_ok=True)
base=Path('/home/icasula/e2-integration-me1/out/t579-qemu/bench')
commands=[shlex.split(l) for l in (base/'build.log').read_text().splitlines() if l.startswith('aarch64-linux-gnu-gcc ') and ' -c ' in l]
with (q/'reproduce.log').open('w') as log:
 for name in ['lift_dispatch.o','lift_videoout.o']:
  cmd=next(c[:] for c in commands if Path(c[-1]).name==name)
  source=r/'runtime/switch/source'/name.replace('.o','.c')
  if name=='lift_dispatch.o':
   text=source.read_text();old='uint64_t me1_diag_block(uint64_t block) { lift_quota_tick(); return block; }'
   assert text.count(old)==1
   source=q/'lift_dispatch.c';source.write_text(text.replace(old,'volatile uint64_t e2_guest_blocks; uint64_t me1_diag_block(uint64_t block) { __atomic_fetch_add(&e2_guest_blocks,1,__ATOMIC_RELAXED); lift_quota_tick(); return block; }'))
  cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(q/name)
  cmd[1:1]=['-I'+str(r/'runtime/switch/source')]
  subprocess.run(cmd,stdout=log,stderr=log,check=True)
 link=json.loads(Path('/home/icasula/e2-t57-nro57-resource-diag/out/t628/qemu-link.json').read_text())
 for i,x in enumerate(link):
  if Path(x).name in ['lift_dispatch.o','lift_videoout.o']:link[i]=str(q/Path(x).name)
  if x.startswith('-Wl,-Map='):link[i]='-Wl,-Map='+str(q/'qemu.map')
 link[link.index('-o')+1]=str(q/'lift-host76')
 subprocess.run(link,stdout=log,stderr=log,check=True)
d=json.loads(Path('/home/icasula/e2-t57-nro57-resource-diag/out/t628/gate-build.json').read_text())
d.update(binary=str(q/'lift-host76'),binary_sha256=hashlib.sha256((q/'lift-host76').read_bytes()).hexdigest(),source_revision='861b5d41',scope='B1 VC mock plus production candidate76 HLE lookup/dispatch. Host me1_diag_block provider; no Switch syscall/audio/physical validation.')
(q/'gate-build.json').write_text(json.dumps(d,indent=2))
# Run tests/t344_nro33/qemu_first_flips.py with this gate-build.json and a new --out.
