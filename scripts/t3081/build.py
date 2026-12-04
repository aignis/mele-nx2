"""Prototype compile/link only, explicitly not a measured or validated delivery."""
from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3081';B=Path('/tmp/me1-build/t3081');B.mkdir(parents=True,exist_ok=True)
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/'])>40*1024**3
subprocess.run(['python3',str(W/'scripts/t3081/prepare.py')],check=True)
# Headers are frozen to the selected T2030 source, never another worktree HEAD.
for rel in ['runtime/bare/guest_context_asm.h','runtime/bare/hle_call.h']:
 (B/Path(rel).name).write_bytes(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','59e6f053:'+rel]))
for src,name in [(O/'sw_trampoline.S','sw_trampoline.o'),(W/'scripts/t3081/counters.c','counters.o')]:
 cmd=['aarch64-linux-gnu-gcc','-O2','-pthread','-I'+str(B),'-c',str(src),'-o',str(B/name)]
 subprocess.run(cmd,check=True);print('COMPILE',name,flush=True)
q=json.loads((R/'out/t3074/link-receipt.json').read_text());old=str(R/'out/t2030-fast-path/linux-objects/sw_trampoline.o');assert old in q['selected']
cmd=[str(B/'sw_trampoline.o') if x==old else x.replace(str(R/'out/t3074'),str(O)) for x in q['command']];cmd.insert(1,str(B/'counters.o'))
with (O/'prototype-link.log').open('w') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
(O/'prototype.json').write_text(json.dumps(dict(status='PROTOTYPE_LINK_ONLY_NOT_MEASURED',command=cmd,limits=['No new object provenance receipts yet.','No window controller or readout yet.','Full bridge ABI/reentry and conservation not tested.','No candidate attribution or overhead measurement.']),indent=2));print('PROTOTYPE_LINK_ONLY',flush=True)
