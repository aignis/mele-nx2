"""Package exact84 evidence and one-object E2 composition recipe."""
from pathlib import Path
import json,hashlib,shutil,subprocess
R=Path(__file__).resolve().parents[3];O=R/'out/t1076/exact84';W=Path('/mnt/v/masseffect/me1-sw2/out/t1076/exact84')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def git(*a):return subprocess.check_output(['git','-C',str(R),*a],text=True).strip()
assert git('status','--porcelain')==''
m=json.loads((O/'build.json').read_text());summary=json.loads((W/'summary.json').read_text());reg=json.loads((W/'preregistration.json').read_text())
assert sha(m['reference84_elf'])==m['reference84_sha256']
for p,v in json.loads((W/'reference84.json').read_text()).items():assert sha(p)==v['sha256']
assert all(sha(p)==v for p,v in m['unchanged_inputs'].items())
assert all(sha(p)==v for p,v in reg['pins'].items())
assert json.loads((W/'audit.json').read_text())['status']=='PASS'
assert all(x['result']=='AAPCS64_PASS' for x in json.loads((O/'abi/results.json').read_text()))
assert json.loads((O/'test/result.json').read_text())['corpus_entries']==75320
for folder in ['abi','test']:
 dest=W/folder
 if not dest.exists():shutil.copytree(O/folder,dest)
# Includes the historical implementation commit and the new exact84 evidence scripts.
subprocess.run(['git','-C',str(R),'bundle','create',str(W/'candidate.bundle'),'HEAD','^8588962f'],check=True)
recipe=dict(task='T1076 (contador del despacho)',commit=git('rev-parse','HEAD'),branch=git('branch','--show-current'),status='isolated experimental delivery; never promote from diagnostic measurements alone',base='exact NRO84; keep its control ELF/NRO and its effective configuration',reference_elf_sha256=m['reference84_sha256'],reference84_pins=json.loads((W/'reference84.json').read_text()),reference_dispatch_object_sha256=m['reference84_object_sha256'],replacement=dict(file='candidate-switch.o',sha256=sha(W/'candidate-switch.o'),link_name='dispatch_gen.o',source='candidate.c',source_sha256=sha(W/'candidate.c')),retained_control=dict(file='control-switch.o',sha256=sha(W/'control-switch.o'),note='machine code/data/relocations reproduce original84 object; debug paths differ'),actions=['Compose only from integration/me1 using the authorized producer. Start from the effective84 payload, in a separate build directory. Reject a different original dispatch object hash.','Replace only dispatch_gen.o with candidate-switch.o in the isolated link input set. Do not rebuild other objects or replace corpus, libraries, bridge, flags, waits, DMB, graphics or sampling policy.','Clean link using run-link, verify receipts for all effective inputs, then check_nro. Inspect linked recomp_lookup_guest: OFF branch must bypass ldadd; recomp_note_target and indirect bridge unchanged.','Record final ELF/NRO hashes, configuration and one-object substitution receipt. Preserve84 binary reference. Horizon validation remains pending; no FTP.'],configuration=dict(native=reg['environment'],sampling='OFF initial value, unchanged; no sampler or debugger',counter='global symbol retained; freezes OFF; counts misses ON; modulo65536 among counted calls',reference_production_note_target='ret stub, unchanged'),results=summary,limitations=['Native measurements use common85863e1b paths/harness adaptation, VC mock and paced silent audio.','No exact game CPU-work equivalence is certified; strict signatures and phase coverage remain diagnostic.','No frame rate or whole-game gain; Switch physical validation pending.'])
save(W/'e2-recipe.json',recipe)
files={str(p.relative_to(W)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(W.rglob('*')) if p.is_file() and p.name not in ['receipt.json','verification.log']}
save(W/'receipt.json',dict(status='PASS',commit=git('rev-parse','HEAD'),branch=git('branch','--show-current'),files=files))
for name,data in files.items():assert sha(W/name)==data['sha256'] and (W/name).stat().st_size==data['bytes']
(W/'verification.log').write_text('PASS '+str(len(files))+' artifacts verified; original84 and all unchanged inputs preserved; Horizon pending.\n')
print('PACKAGE PASS',len(files),git('rev-parse','--short=8','HEAD'))
