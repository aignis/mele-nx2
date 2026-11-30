"""Seal exact84 hash-only experiment without touching the original payload."""
from pathlib import Path
import json,hashlib,subprocess,shutil
R=Path(__file__).resolve().parents[3];O=R/'out/t1086/exact84';W=Path('/mnt/v/masseffect/me1-sw2/out/t1086/exact84')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def git(*a):return subprocess.check_output(['git','-C',str(R),*a],text=True).strip()
assert git('status','--porcelain')==''
m=json.loads((O/'build.json').read_text());reg=json.loads((W/'preregistration.json').read_text());summary=json.loads((W/'summary.json').read_text())
assert sha(m['reference84_elf'])==m['reference84_sha256']
assert all(sha(k)==v['sha256'] for k,v in json.loads((W/'reference84.json').read_text()).items())
assert all(sha(p)==v for p,v in m['unchanged_inputs'].items())
assert all(sha(p)==v for p,v in reg['pins'].items())
assert json.loads((W/'audit.json').read_text())['status']=='PASS'
assert all(x['pass_gate'] for x in json.loads((W/'qemu-gates.json').read_text()))
for folder in ['abi','test','qemu-control','qemu-candidate']:
 shutil.copytree(O/folder,W/folder,dirs_exist_ok=False)
subprocess.run(['git','-C',str(R),'bundle','create',str(W/'candidate.bundle'),'HEAD','^8588962f'],check=True)
recipe=dict(task='T1086 (tabla hash completa)',commit=git('rev-parse','HEAD'),branch=git('branch','--show-current'),reference84_elf=m['reference84_elf'],reference84_elf_sha256=m['reference84_sha256'],original_object_sha256=m['reference84_object_sha256'],replacement_sha256=sha(W/'candidate-switch.o'),source_sha256=sha(W/'candidate.c'),configuration=reg['environment'],counter='exact84 unchanged; includes OFF calls; no1a',lookup='immutable uint64 hash; no site cache; one object replacement; compile-time selection',additional_immutable_bytes=m['hash_bytes'],measurements=summary,status='experimental; not selected unless native gate passes; Horizon pending',actions=['Use integration/me1 authorized producer and preserve exact84 reference/configuration. Reject differing original dispatch_gen.o hash.','Use isolated build and replace only dispatch_gen.o with candidate-switch.o. Never link both. No other objects or libraries may change.','Clean run-link then check_nro; record effective inputs and final ELF/NRO hashes. No FTP.','Restore original dispatch_gen.o and exact84 link inputs to return to control.'],limits=['Native common85863e1b adapter uses VC mock and paced silent audio.','Signatures differing do not establish equal game work; no FPS claim.','No Horizon validation.'])
save(W/'e2-recipe.json',recipe)
files={str(p.relative_to(W)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(W.rglob('*')) if p.is_file() and p.name not in ['receipt.json','verification.log']}
save(W/'receipt.json',dict(status='PASS',commit=git('rev-parse','HEAD'),files=files))
for name,v in files.items():assert sha(W/name)==v['sha256'] and (W/name).stat().st_size==v['bytes']
(W/'verification.log').write_text('PASS '+str(len(files))+' artifacts verified; original84 unchanged; Horizon pending.\n')
print('PACKAGE PASS',len(files),git('rev-parse','--short=8','HEAD'),flush=True)
