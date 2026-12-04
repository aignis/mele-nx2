"""Prototype compile/link only, explicitly not a measured or validated delivery."""
from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3081/measured';O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3081');B.mkdir(parents=True,exist_ok=True)
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/'])>40*1024**3
subprocess.run(['python3',str(W/'scripts/t3081/prepare.py')],check=True)
# Headers are frozen to the selected T2030 source, never another worktree HEAD.
for rel in ['runtime/bare/guest_context_asm.h','runtime/bare/hle_call.h']:
 (B/Path(rel).name).write_bytes(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','59e6f053:'+rel]))
C=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','e2/t3081-shim-counts'],text=True).strip()
for src,name in [(R/'out/t3081/sw_trampoline.S','sw_trampoline.o'),(W/'scripts/t3081/counters.c','counters.o')]:
 cmd=['aarch64-linux-gnu-gcc','-O2','-pthread','-I'+str(B),'-c',str(src),'-o',str(B/name)]
 wrap=['python3',str(W/'scripts/t1987/compile_with_receipt.py'),'--object',str(B/name),'--output-receipt',str(O/(name+'.receipt.json')),'--source-repo',str(R),'--source-commit',C]
 if name=='counters.o':wrap+=['--source','scripts/t3081/counters.c='+str(src)]
 else:
  oldcommit='59e6f0534bb8a217da39e127a8b58a2824a3471d'
  spec=dict(command=['python3',str(W/'scripts/t3081/prepare.py')],script=dict(repo=str(R),commit=C,git_path='scripts/t3081/prepare.py',local_path=str(W/'scripts/t3081/prepare.py')),inputs=[dict(repo=str(R),commit=oldcommit,git_path='runtime/switch/source/sw_trampoline.S',local_path=str(R/'out/t3081/original.S'))],outputs=[str(src)])
  (R/'out/t3081/original.S').write_bytes(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',oldcommit+':runtime/switch/source/sw_trampoline.S']))
  specfile=O/'transform-spec.json';specfile.write_text(json.dumps(spec));wrap+=['--source-commit',oldcommit,'--generated-source',str(src),'--transform-spec',str(specfile)]
  for h in ['guest_context_asm.h','hle_call.h']:wrap+=['--header','runtime/bare/'+h+'='+str(B/h)]
 subprocess.run(wrap+['--',*cmd],check=True);shutil.copyfile(B/name,O/name);print('COMPILE',name,flush=True)
subprocess.run(['aarch64-linux-gnu-gcc','-static','-O2',str(W/'scripts/t3081/dump.c'),'-o',str(O/'dump')],check=True)
q=json.loads((R/'out/t3074/link-receipt.json').read_text());old=str(R/'out/t2030-fast-path/linux-objects/sw_trampoline.o');assert old in q['selected']
cmd=[str(O/'sw_trampoline.o') if x==old else x.replace(str(R/'out/t3074'),str(O)) for x in q['command']];cmd.insert(1,str(O/'counters.o'))
with (O/'prototype-link.log').open('w') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
(O/'prototype.json').write_text(json.dumps(dict(status='PROTOTYPE_LINK_ONLY_NOT_MEASURED',command=cmd,limits=['No new object provenance receipts yet.','No window controller or readout yet.','Full bridge ABI/reentry and conservation not tested.','No candidate attribution or overhead measurement.']),indent=2));print('PROTOTYPE_LINK_ONLY',flush=True)

commit=C
# Relocate the unchanged semantic probes by common symbols, then verify every instruction.
tail=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','e2/t3074-thor-control:scripts/t3074/compose.py'],text=True).split('nm=subprocess.check_output',1)[1]
tail='nm=subprocess.check_output'+tail;tail=tail.replace("task='T3074'","task='T3081'")
import struct
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
old=R/'out/t3074';newsel={str(O/'sw_trampoline.o') if p.endswith('/sw_trampoline.o') else p:h for p,h in q['selected'].items()};newsel[str(O/'sw_trampoline.o')]=sha(O/'sw_trampoline.o');newsel[str(O/'counters.o')]=sha(O/'counters.o');selected=q['selected'];bad=next(p for p in selected if p.endswith('/sw_trampoline.o'));good=str(O/'sw_trampoline.o')
exec(compile(tail,'relocate-probes','exec'))
