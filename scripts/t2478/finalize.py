"""Certify exact effective link inputs and preserved F4; retain provenance limits."""
from pathlib import Path
import hashlib,json,subprocess,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2478-semaphore-substep'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
x=read(O/'verification.json');x['effective_delta']={}
for target,base in [('thor',R/'out/t2438-f4-thor'),('switch',R/'out/t2438-f4-switch')]:
 a=read(base/'identity.json')['selected'][target];b=read(O/target/'identity.json')['selected'][target]
 an={Path(p).name:(p,h) for p,h in a.items()};row=read(O/target/'identity.json');old=row['replaced'];new=row['new']
 assert len(a)==len(b) and {p:h for p,h in a.items() if p!=old}=={p:h for p,h in b.items() if p!=new}
 assert sha(old)==a[old] and sha(new)==b[new]
 x['effective_delta'][target]=dict(replaced=old,old_sha256=a[old],new=new,new_sha256=b[new],preserved=len(a)-1)
rec=read(O/'thor-compile.json');assert rec['compile_returncode']==0 and rec['object']['sha256']==sha(O/'thor-lift_threads.o')
for h in rec['headers']:assert h['git_blob_sha256']==h['sha256_before']==h['sha256_after']
assert rec['sources'][0]['sha256_before']==rec['sources'][0]['sha256_after']==sha(O/'native-source/scripts/t2039/lift_threads.c')
assert len(rec['transformations'])==1 and rec['transformations'][0]['returncode']==0
assert sha(O/'thor-original.c')==read(R/'out/t2039-thor-f1/lift_threads.receipt.json')['sources'][0]['git_blob_sha256']
deps=(O/'thor.d').read_text().replace('\\\n',' ').split(':',1)[1].split();x['native_depfiles']={p:sha(p) for p in deps}
x['reference_preserved']={}
for p,h in [('t2438-f4-thor/thor.elf','260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2'),('t2438-f4-switch/F4-ME1.nro','054db359aed37359cefea2b68b6942e8b6fdcee2a7c33b82835f1afbb5d640f3')]:
 assert sha(R/'out'/p)==h;x['reference_preserved'][p]=h
x['received_source_object_receipt']=dict(path='out/t2472/candidate.o.receipt.json',sha256=sha(R/'out/t2472/candidate.o.receipt.json'),effective_object=read(O/'switch/identity.json')['new'])
x['recipe_commands']=['wsl -d Ubuntu -- python3 '+str(W/'scripts/t2478/compose.py'),'wsl -d Ubuntu -- python3 '+str(W/'scripts/t2478/finalize.py'),'python scripts/t2475/prepare.py --candidate-elf V:/masseffect/me1-sw2/out/t2478-semaphore-substep/thor/thor.elf --candidate-identity V:/masseffect/me1-sw2/out/t2478-semaphore-substep/thor/identity.json --output t2478-thor2']
(O/'verification.json').write_text(json.dumps(x,indent=2)+'\n');print('PASS_EFFECTIVE_OBJECT_SOURCE_RECEIPTS_F4_PRESERVED')
