from pathlib import Path
import json,hashlib,struct
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I03-immutable-fastpath';E=O/'isa-evidence-t1815';I=R/'out/night-20261201/I02-quota-native'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def ck(x):
 p=Path(x['path']);p=p if p.is_absolute() else R/p
 assert sha(p)==x['sha256'],str(p)
 if 'bytes' in x:assert p.stat().st_size==x['bytes']
pf=read(O/'preflight.json');parent=read(I/'isa.json');assert parent['status']=='PASS_ISA_ONLY'
assert parent['hashes']['verification']==sha(I/'verification.json')==pf['parent_verification']['sha256']
for k in ['recipe','frozen_inputs','parent_effective_inputs','link_command','corpus_response','expected_ordered_LOAD','crt_inputs','parent_nacp','incremental_expectations']:ck(pf[k])
for x in pf['reusable_evidence']+pf['tool_identities']:ck(x)
for p,h in parent['evidence'].items():assert sha(R/p)==h,p
before=read(O/'parent-effective-inputs.json');after=read(O/'frozen-inputs.json');assert len(before)==len(after)==546
changed=[]
for a,b in zip(before,after):
 ck(a);ck(b);assert Path(a['path']).name==Path(b['path']).name
 if a['sha256']!=b['sha256']:changed.append(Path(b['path']).name)
assert changed==['bare_dispatch_guest.o','dispatch_gen.o']
rec=read(R/'out/night-20261201/immutable-fastpath-on-quota/compose-recipe.json')
for x in rec['objects']:
 ck(x);assert sha(R/x['receipt'])==x['receipt_sha256'];assert read(R/x['receipt'])['object']['sha256']==x['sha256']
 scan=read(R/(x['path']+'.isa.json'));assert not scan['prohibited'] and not scan['observed_sme_sve']
normalize=lambda a:['MAP' if x.startswith('-Wl,-Map,') else 'OUTPUT' if i and a[i-1]=='-o' else x for i,x in enumerate(a)]
assert normalize(read(O/'link-command.json')['command'])==normalize(read(I/'link-command.json')['command'])
assert read(O/'expected-loads.json')==read(I/'expected-loads.json')
(E/'inheritance.json').write_text(json.dumps(dict(status='PASS',parent_isa_sha256=sha(I/'isa.json'),recipe_sha256=sha(R/'out/night-20261201/immutable-fastpath-on-quota/compose-recipe.json'),unchanged=544,changed=changed,parent_evidence_rehashed=True,object_receipts_and_ISA_reused=True),indent=2));print('INHERITANCE_PASS')
