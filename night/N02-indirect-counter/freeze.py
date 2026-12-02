from pathlib import Path
import hashlib,json,subprocess,datetime,os,shutil
R=Path('/mnt/v/masseffect/me1-sw2'); O=R/'out/night-20261201/N02-indirect-counter'; P=R/'out/139-no-stack-dmb'; E=R/'out/night-20261201/indirect-counter'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def item(p):return {'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size}
def put(n,j):(O/n).write_text(json.dumps(j,indent=2))
v=json.loads((P/'verification.json').read_text()); m=json.loads((P/'base-133-manifest.json').read_text()); l=json.loads((P/'link-inputs/link-command.json').read_text()); recipe=json.loads((E/'compose-recipe.json').read_text())
assert v['artifacts']['nro']['sha256']=='ccc04f16c15d9a2c51abe3d078c6d60ee007ca3b33d3da069b92c0f2beb82636'
for x in v['artifacts'].values():assert sha(R/x['path'])==x['sha256']
inputs=[]
for p in (P/'link-inputs/corpus.rsp').read_text().splitlines():inputs.append(item(Path(p)))
assert len(inputs)==466
for x in m['runtime_objects_66']:
 p=Path(l['cwd'])/x['name']; assert sha(p)==x['sha256'];inputs.append(item(p))
archives=json.loads((P/'link-inputs/preserved-archives.json').read_text())
for a in archives:
 assert sha(Path(a['original']))==a['sha256']==sha(Path(a['preserved']));inputs.append(item(Path(a['original'])))
assert len(inputs)==546
for n in ['verification.json','review-final.txt','startup-review.txt','isa.json','startup-dossier.json','link-inputs/link-command.json','link-inputs/corpus.rsp','base-133-manifest.json','wrapper-consumers.json']:
 dst=O/'parent'/n;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(P/n,dst)
shutil.copy2(E/'compose-recipe.json',O/'recipe-at-preflight.json')
cmd=l['command'].copy(); B=Path('/mnt/v/masseffect/build/t1763-N02'); T=Path('/tmp/me1-build/t1763-N02'); target='N02-indirect-counter-ME1'
cmd=[f'-Wl,-Map,{B}/{target}.map' if x.startswith('-Wl,-Map,') else str(B/(target+'.elf')) if x==l['command'][-1] else x for x in cmd]
put('link-command.json',{'cwd':str(T),'command':cmd})
put('frozen-inputs.json',inputs)
commit=subprocess.check_output(['git','-C','/home/icasula/e1-spin-fastpath/src','rev-parse','integration/me1'],text=True).strip()
put('preflight.json',{'task':'T1763','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'INPUTS_FROZEN_READY_FOR_LINK' if recipe.get('objects_ready') else 'WAITING_E1','interface':'indirect-counter-v1','parent':v['artifacts'],'parent_evidence':[item(p) for p in (O/'parent').rglob('*') if p.is_file()],'input_recipe':item(E/'compose-recipe.json'),'recipe_snapshot':item(O/'recipe-at-preflight.json'),'frozen_inputs':item(O/'frozen-inputs.json'),'objects_ready':recipe.get('objects_ready'),'replace_only':'dispatch_gen.o','expected_old_sha256':recipe.get('composition',{}).get('expected_old_sha256'),'integration_reference':{'repository':'/home/icasula/e1-spin-fastpath/src','ref':'integration/me1','commit':commit},'commands':{'link':item(O/'link-command.json'),'post_link':['patch_replay_libgcc.py RAW FINAL','nacptool --create (same parent metadata)','elf2nro FINAL NRO --nacp=NACP','scripts/check_nro.py NRO FINAL']},'required_gates':['objects_ready true, BANKS_PASS and compile receipt hash matching selected object','All 546 frozen input hashes preserved except dispatch_gen.o','554 ordered LOAD exact normalized against parent and 133','Clean link, check_nro, startup dossier then independent review and ISA'],'preserve':['N01 corpus','wrappers','renderer','driver','profiler','startup/UI'],'provenance':'PARTIAL_DIAGNOSTIC; inherited objects preserved by hash, not source-object accredited','gain':'unknown, no physical measurements','ftp':False})
print('PREFLIGHT_FROZEN',len(inputs),commit)
