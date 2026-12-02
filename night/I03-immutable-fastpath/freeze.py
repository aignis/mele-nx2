from pathlib import Path
import json,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=Path(__file__).resolve().parent;I=R/'out/night-20261201/I02-quota-native';Q=R/'out/night-20261201/immutable-fastpath-on-quota'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def item(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def put(n,v):(O/n).write_text(json.dumps(v,indent=2))
q=read(Q/'compose-recipe.json');iv=read(I/'verification.json');pre=read(I/'preflight.json');assert q['objects_ready'] and q['parent_sha256']==sha(I/'verification.json')
for a in iv['artifacts'].values():assert sha(R/a['path'])==a['sha256']
base=read(I/'frozen-inputs.json');frozen=[dict(x) for x in base];subs=[]
for obj in q['objects']:
 p=R/obj['path'];assert sha(p)==obj['sha256'];assert read(R/obj['receipt'])['object']['sha256']==sha(p)
 matches=[x for x in frozen if Path(x['path']).name==p.name];assert len(matches)==1;old=dict(matches[0]);matches[0].update(item(p));subs.append(dict(name=p.name,before=old,after=item(p),receipt=item(R/obj['receipt'])))
assert len(frozen)==546 and sum(a['sha256']==b['sha256'] for a,b in zip(base,frozen))==544
for x in base+frozen:assert sha(x['path'])==x['sha256']
put('parent-effective-inputs.json',base);put('frozen-inputs.json',frozen);put('selected-object.json',subs)
for n in ['expected-loads.json','crt-inputs.json']:shutil.copy2(I/n,O/n)
l=read(I/'link-command.json');l['cwd']='/tmp/me1-build/t1811-I03';build='/mnt/v/masseffect/build/t1811-I03';target='I03-immutable-fastpath-ME1'
for j,a in enumerate(l['command']):
 if a.startswith('-Wl,-Map,'):l['command'][j]='-Wl,-Map,'+build+'/'+target+'.map'
 elif j and l['command'][j-1]=='-o':l['command'][j]=build+'/'+target+'.elf'
put('link-command.json',l);shutil.copy2(I/'I02-quota-native-ME1.nacp',O/(target+'.nacp'))
pre.update(task='T1811',interface='I03-immutable-fastpath-preflight-v1',parent='I02-quota-native',parent_verification=item(I/'verification.json'),parent_artifacts=iv['artifacts'],recipe=item(Q/'compose-recipe.json'),frozen_inputs=item(O/'frozen-inputs.json'),parent_effective_inputs=item(O/'parent-effective-inputs.json'),substitution=subs,unchanged_inputs=544,link_command=item(O/'link-command.json'),expected_ordered_LOAD=item(O/'expected-loads.json'),crt_inputs=item(O/'crt-inputs.json'),parent_nacp=item(O/(target+'.nacp')),reusable_evidence=[item(Q/n) for n in ['compose-recipe.json','verification.json','transform-analysis.json','results.json','results-extended.json','results-gates.json']]+[item(R/o['receipt']) for o in q['objects']],staging=dict(cwd=l['cwd'],outputs=build),declared_delta=dict(immutable_probe=True,index_export_only=True,I02_quota_preserved=True))
put('incremental-expectations.json',pre['declared_delta']);pre['incremental_expectations']=item(O/'incremental-expectations.json');put('preflight.json',pre);print('FROZEN_544_UNCHANGED')
