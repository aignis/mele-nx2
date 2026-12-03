"""Receive E1 object, build native Thor adapter, link cleanly; no tests or device."""
from pathlib import Path
import json,subprocess,hashlib,sys,shlex,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2478-semaphore-substep';B=Path('/tmp/me1-build/t2478');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,log):
 with (O/log).open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
assert min(shutil.disk_usage(x).free for x in ['/mnt/c','/mnt/v','/tmp'])>40*1024**3
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];commit=subprocess.check_output(G+['rev-parse','e2/t2478-semaphore-substep'],text=True).strip()
row=read(R/'out/t2472/switch-objects.json')['objects'][1];obj=Path(row['object']);rec=Path(row['receipt']);r=read(rec)
assert sha(obj)==row['sha256']==r['object']['sha256'] and sha(rec)==row['receipt_sha256']
for x in r['sources']+r['headers']:
 assert sha(Path(x['local_path']))==x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
 assert hashlib.sha256(subprocess.check_output(G+['show',x['commit']+':'+x['git_path']])).hexdigest()==x['git_blob_sha256']
assert subprocess.check_output(G+['show',commit+':runtime/switch/source/lift_threads.c'])==Path(r['sources'][0]['local_path']).read_bytes()
# Restore only the recorded native Thor adapter inputs; retain native ABI flags.
S=O/'native-source';S.mkdir(exist_ok=True)
old=read(R/'out/t2039-thor-f1/lift_threads.receipt.json')
for x in old['sources']+old['headers']:
 p=S/x['git_path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(G+['show',x['commit']+':'+x['git_path']]))
src=S/'scripts/t2039/lift_threads.c';original=O/'thor-original.c';original.write_bytes(src.read_bytes())
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
cmd=[v.replace('/tmp/me1-build/t2039/source',str(S)) for v in old['command']];cmd[cmd.index('-o')+1]=str(O/'thor-lift_threads.o');cmd[cmd.index('-MF')+1]=str(B/'thor.d')
# Generated source retains the same filename and include lookup as the original adapter.
spec=dict(name='exact-seven-T2472-hunks-over-frozen-Thor-adapter',command=['python3',str(W/'scripts/t2478/adapt.py'),str(src)],script=dict(local_path=str(W/'scripts/t2478/adapt.py'),git_path='scripts/t2478/adapt.py'),inputs=[dict(local_path=str(original)),dict(local_path=r['sources'][0]['local_path'],git_path='runtime/switch/source/lift_threads.c')],outputs=[str(src)])
receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(O/'thor-lift_threads.o'),receipt_path=str(O/'thor-compile.json'),command=cmd,source_repo=str(R),source_commit=commit,generated_sources=[str(src)],headers=[(x['git_path'],str(S/x['git_path'])) for x in old['headers']],depfile=str(B/'thor.d'),transform_specs=[spec],object_name='lift_threads.o')
(O/'thor-compile.log').write_text(stdout+stderr);assert rc==0,stderr
shutil.copy2(B/'thor.d',O/'thor.d')
for target,base,replacement in [('thor',R/'out/t2438-f4-thor',O/'thor-lift_threads.o'),('switch',R/'out/t2438-f4-switch',obj)]:
 out=O/target;out.mkdir(exist_ok=True);ident=read(base/'identity.json');selected=ident['selected'][target].copy();oldpath=next(p for p in selected if Path(p).name=='lift_threads.o')
 for p,h in selected.items():assert sha(p)==h
 del selected[oldpath];selected[str(replacement)]=sha(replacement)
 command=[v for t in ident['commands'][target] for v in (shlex.split(Path(t[1:]).read_text()) if t.startswith('@') else [t])]
 command=[str(replacement) if t==oldpath else '-Wl,-Map,'+str(out/(target+'.map')) if t.startswith('-Wl,-Map,') else t for t in command];command[command.index('-o')+1]=str(out/(target+'.elf'))
 assert {x for x in command if x.endswith(('.o','.a'))}==set(selected)
 save(out/'identity.json',dict(task='T2478',selected={target:selected},commands={target:command},replaced=oldpath,new=str(replacement),base_identity_sha256=sha(base/'identity.json')))
 (out/'run-link.sh').write_text('#!/bin/sh\nset -eu\ncd '+shlex.quote(str(out))+'\n'+shlex.join(command)+' > link.log 2>&1\n')
 assert not (out/(target+'.elf')).exists(),'Clean output required'
 env=read(base/'link-command.json')['env'] if target=='switch' else {}
 import os
 os.environ.update(env)
 run(['sh',str(out/'run-link.sh')],target+'-driver.log')
 loads={x[5:].strip() for x in (out/(target+'.map')).read_text().splitlines() if x.startswith('LOAD ')};assert set(selected)<=loads and oldpath not in loads
 for p,h in selected.items():assert sha(p)==h
 if target=='switch':
  run(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(out/'switch.elf'),str(out/'switch-nx2.elf')],'patch.log')
  run(['/opt/devkitpro/tools/bin/elf2nro',str(out/'switch-nx2.elf'),str(out/'semaphore-ID-substep-ME1.nro'),'--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log')
  run(['python3',str(W/'scripts/check_nro.py'),str(out/'semaphore-ID-substep-ME1.nro'),str(out/'switch-nx2.elf')],'check_nro.log')
save(O/'verification.json',dict(task='T2478',status='LINK_CHECK_NRO_PASS_THOR_NOT_RUN',source_commit=commit,E1_object=row,thor_compile_receipt_sha256=sha(O/'thor-compile.json'),tests_E1_repeated=False,full_F5=False,limits=['Only semaphore wake targeting; global lock remains','Historical Thor adapter retained with exact seven E1 hunks; inherited header provenance gaps remain','No QEMU/ISA/review claim, no upload or performance acceptance'],artifacts={str(p.relative_to(O)):sha(p) for d in [O/'thor',O/'switch'] for p in d.iterdir() if p.suffix in ['.elf','.nro','.map']}))
print('PASS_LINK_CHECK_NRO_NO_DEVICE')
