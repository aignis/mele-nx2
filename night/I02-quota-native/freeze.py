"""Freeze I02 from effective I01 with only T1800 dispatch assembly replaced. Read-only inputs."""
from pathlib import Path
import hashlib,json,subprocess,re,shutil,struct,datetime
R=Path('/mnt/v/masseffect/me1-sw2');I=R/'out/night-20261201/I01-dispatch-control';Q=R/'out/night-20261201/quota-native';O=R/'out/night-20261201/I02-quota-native';O.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def item(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def put(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
def resolve(p):return Path(p) if p.startswith('/') else R/p
q=read(Q/'compose-recipe.json');ip=read(I/'preflight.json');iv=read(I/'verification.json')
assert q['objects_ready'] and q['parent_sha256']==sha(I/'verification.json')
assert q['parent_nro_sha256']==iv['artifacts']['nro']['sha256']
for a in iv['artifacts'].values():assert sha(resolve(a['path']))==a['sha256']
base=read(I/'frozen-inputs.json')
for sub in ip['substitution']:
 matches=[x for x in base if Path(x['path']).name==sub['name']];assert len(matches)==1;matches[0].update(sub['after'])
assert len(base)==546
for x in base:assert sha(x['path'])==x['sha256'],x['path']
sub=q['substitution'][0];assert len(q['substitution'])==1 and sub['name']=='bare_dispatch_guest.o'
before=next(x for x in base if Path(x['path']).name==sub['name']);assert before['sha256']==sub['before']['sha256']
obj=resolve(sub['after']['path']);assert sha(obj)==sub['after']['sha256'];rec=read(resolve(sub['receipt']));assert rec['object']['sha256']==sha(obj)
frozen=[dict(x) for x in base]
for x in frozen:
 if x['path']==before['path']:x.update(item(obj))
assert sum(a['sha256']==b['sha256'] for a,b in zip(base,frozen))==545
assert frozen==read(Q/'frozen-effective-inputs.json')
put('parent-effective-inputs.json',base);put('frozen-inputs.json',frozen);put('selected-object.json',[dict(name=sub['name'],before=before,after=item(obj),receipt=item(resolve(sub['receipt'])))])
loads=read(I/'expected-loads.json');actual=[x.strip() for x in resolve(iv['artifacts']['map']['path']).read_text().splitlines() if x.startswith('LOAD ')]
assert actual==loads and len(loads)==554;put('expected-loads.json',loads)
crt=read(I/'crt-inputs.json')
for x in crt:assert sha(x['path'])==x['sha256']
put('crt-inputs.json',crt)
cmd=read(I/'link-command.json')['command'].copy();build='/mnt/v/masseffect/build/t1805-I02';cwd='/tmp/me1-build/t1805-I02';target='I02-quota-native-ME1'
for i,a in enumerate(cmd):
 if a.startswith('-Wl,-Map,'):cmd[i]='-Wl,-Map,'+build+'/'+target+'.map'
 elif i and cmd[i-1]=='-o':cmd[i]=build+'/'+target+'.elf'
put('link-command.json',dict(cwd=cwd,command=cmd,execute=False,inherited_from=item(I/'link-command.json'),only_map_and_output_paths_changed=True))
rsp=Path(next(a[1:] for a in cmd if a.startswith('@')));assert len(rsp.read_text().splitlines())==466
assert rsp.read_text().splitlines()==[x['path'] for x in frozen[:466]]
nacp=O/(target+'.nacp');shutil.copy2(I/'I01-dispatch-control-ME1.nacp',nacp)
tools=[]
for x in ip['tool_identities']:
 p=Path(x['path']);assert sha(p)==x['sha256'];tools.append(item(p))
# Enumerate exact relocations and barrier instructions for incremental final auditor.
bin=Path('/opt/devkitpro/devkitA64/bin')
def inspect(p,name):
 reloc=subprocess.check_output([str(bin/'aarch64-none-elf-readelf'),'-rW',str(p)],text=True);(O/(name+'-relocations.txt')).write_text(reloc)
 dis=subprocess.check_output([str(bin/'aarch64-none-elf-objdump'),'-d',str(p)],text=True);(O/(name+'-disassembly.txt')).write_text(dis)
 barriers=[re.split(r'\s+',line.strip(),3)[-1] for line in dis.splitlines() if re.search(r'\b(dmb|dsb|isb)\b',line)]
 tls=[line.strip() for line in reloc.splitlines() if 'TLSLE' in line]
 return barriers,tls
oldbar,oldtls=inspect(Path(before['path']),'parent');newbar,newtls=inspect(obj,'candidate');assert oldbar==newbar
assert len([x for x in newtls if 'lift_preemptive_mode' in x])==4
assert len([x for x in newtls if 'lift_quota_left' in x])==4
assert len(newtls)==len(oldtls)+4
put('incremental-expectations.json',dict(text_delta_bytes=40,added_instructions_per_entry=5,entries=['_recomp_indirect_call','_recomp_indirect_jump'],native_mode_condition='nonzero bypasses quota only after gates and accepted cache target',TLS_relocations=newtls,new_TLS_relocations=4,mode_symbol='lift_preemptive_mode',quota_symbol='lift_quota_left',TLS_ABI='Switch TPIDRRO_EL0 + [504], local-exec TPREL hi12/lo12',barriers_preserved=oldbar,barrier_count=len(oldbar),parent_object=item(Path(before['path'])),candidate_object=item(obj),static_flags_and_immutable_fastpath_excluded=True))
evidence=[]
for root,names in [(Q,['compose-recipe.json','bare_dispatch_guest.o.receipt.json','bare_dispatch_guest.o.isa.json','results.json','results-extended.json','results-gates.json','baseline.log','transform-analysis.json','parent-source-binding.json','production-provider.json','evidence-hashes.json']),(I,['isa.json','review-final.txt','startup-review.txt','verification.json','wrapper-consumers.json','row-relocations.json','startup-dossier.json','repository-identity.json'])]:
 for n in names:evidence.append(item(root/n))
put('preflight.json',dict(task='T1805',interface='I02-quota-native-preflight-v1',status='INPUTS_FROZEN_READY_FOR_E2_LINK',objects_ready=True,parent='I01-dispatch-control',parent_verification=item(I/'verification.json'),parent_artifacts=iv['artifacts'],recipe=item(Q/'compose-recipe.json'),frozen_inputs=item(O/'frozen-inputs.json'),parent_effective_inputs=item(O/'parent-effective-inputs.json'),counts=dict(corpus=466,runtime=66,archives=14),unchanged_inputs=545,substitution=read(O/'selected-object.json'),link_command=item(O/'link-command.json'),corpus_response=item(rsp),expected_ordered_LOAD=item(O/'expected-loads.json'),LOAD_count=554,crt_inputs=item(O/'crt-inputs.json'),parent_nacp=item(nacp),tool_identities=tools,reusable_evidence=evidence,incremental_expectations=item(O/'incremental-expectations.json'),integration_reference=iv['integration_reference'],staging=dict(cwd=cwd,outputs=build,operations=['Verify integration/me1 repository identity, record remote/local refs; no rebuild','Stage all 66 runtime objects by basename from frozen effective inputs (dispatch_gen.o remains I01 hash object; bare_dispatch_guest.o is sole I02 replacement)','Verify all 546 inputs and automatic CRT hashes before inherited link command','Require 554 exact ordered LOAD records; apply inherited frozen ELF patch and NACP/elf2nro tools','check_nro and independent final startup/review/ISA gates remain required']),declared_delta=dict(text_bytes=40,cooperative_code_unchanged=True,DMB_preserved=True,TLS_mode_relocations_added=4,immutable_fastpath=False,global_flags=False),delivery_classification='PARTIAL_DIAGNOSTIC',limits=['Preflight only; no final ELF/NRO or final ISA/startup approval','Unit banks and object ISA reused by hash; no compilation, link, repeated banks or FTP','No physical benefit claimed; inherited source-object coverage incomplete'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
print('READY I02: 546 inputs; 545 unchanged; 554 LOAD; TLS relocations',len(newtls),'barriers',len(oldbar))
