from pathlib import Path
import json,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=Path(__file__).resolve().parent;I=R/'out/night-20261201/I02-quota-native';Q=R/'out/night-20261201/fast-memcmp-active'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def item(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def put(n,v):(O/n).write_text(json.dumps(v,indent=2))
q=read(Q/'compose-recipe.json');
for n,h in q['evidence'].items():assert sha(Q/n)==h,n
for n,h in q['reused_evidence']['sha256'].items():assert sha(R/q['reused_evidence']['base_path']/n)==h,n
iv=read(I/'verification.json');pre=read(I/'preflight.json');assert q['objects_ready'] and q['parent']['sha256']==sha(I/'verification.json')
for a in iv['artifacts'].values():assert sha(R/a['path'])==a['sha256']
base=read(I/'frozen-inputs.json');frozen=[dict(x) for x in base];subs=[]
for obj in q['objects']:
 p=R/obj['path'];assert sha(p)==obj['sha256'];receipt=Q/'ON/lift_dispatch.o.receipt.json';assert read(receipt)['object']['sha256']==sha(p)
 matches=[x for x in frozen if Path(x['path']).name==p.name];assert len(matches)==1;old=dict(matches[0]);matches[0].update(item(p));subs.append(dict(name=p.name,before=old,after=item(p),receipt=item(receipt)))
assert len(frozen)==546 and sum(a['sha256']==b['sha256'] for a,b in zip(base,frozen))==545
for x in base+frozen:assert sha(x['path'])==x['sha256']
put('parent-effective-inputs.json',base);put('frozen-inputs.json',frozen);put('selected-object.json',subs)
for n in ['expected-loads.json','crt-inputs.json']:shutil.copy2(I/n,O/n)
l=read(I/'link-command.json');l['cwd']='/tmp/me1-build/t1830-I04';build='/mnt/v/masseffect/build/t1830-I04';target='I04-memcmp-ME1'
for j,a in enumerate(l['command']):
 if a.startswith('-Wl,-Map,'):l['command'][j]='-Wl,-Map,'+build+'/'+target+'.map'
 elif j and l['command'][j-1]=='-o':l['command'][j]=build+'/'+target+'.elf'
put('link-command.json',l);shutil.copy2(I/'I02-quota-native-ME1.nacp',O/(target+'.nacp'))
pre.update(task='T1830',interface='I04-memcmp-preflight-v1',parent='I02-quota-native',parent_verification=item(I/'verification.json'),parent_artifacts=iv['artifacts'],recipe=item(Q/'compose-recipe.json'),frozen_inputs=item(O/'frozen-inputs.json'),parent_effective_inputs=item(O/'parent-effective-inputs.json'),substitution=subs,unchanged_inputs=545,link_command=item(O/'link-command.json'),expected_ordered_LOAD=item(O/'expected-loads.json'),crt_inputs=item(O/'crt-inputs.json'),parent_nacp=item(O/(target+'.nacp')),reusable_evidence=[item(Q/n) for n in ['compose-recipe.json','activation.json','bank-results.json','object-binding.json']]+[item(Q/n) for n in q['evidence']]+[item(R/q['reused_evidence']['base_path']/n) for n in q['reused_evidence']['sha256']],staging=dict(cwd=l['cwd'],outputs=build),declared_delta=dict(memcmp_build_default_ON=True,global_tier2=False,I02_quota_preserved=True,replace_only='lift_dispatch.o'))
put('incremental-expectations.json',pre['declared_delta']);pre['incremental_expectations']=item(O/'incremental-expectations.json');put('preflight.json',pre);print('FROZEN_545_UNCHANGED')
