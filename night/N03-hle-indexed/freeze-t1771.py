from pathlib import Path
import hashlib,json,subprocess,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/N03-hle-indexed';P=R/'out/night-20261201/N02-indirect-counter';E=R/'out/night-20261201/hle-indexed-133'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def item(p):return {'path':str(p.relative_to(R)) if p.is_relative_to(R) else str(p),'sha256':sha(p),'bytes':p.stat().st_size}
def put(n,j):(O/n).write_text(json.dumps(j,indent=2))
v=json.loads((P/'verification.json').read_text());h=v['artifacts']['nro']['sha256'];assert h=='4f5968318f4136cdf66e4b311e8979491d3bfd9092b6c85589a995f0f839a77f'
for a in v['artifacts'].values():assert sha(R/a['path'])==a['sha256']
for n in ['review-final.txt','startup-review.txt']:assert h in (P/n).read_text()
isa=json.loads((P/'isa.json').read_text());bank=json.loads((P/'bank-identity.json').read_text());assert isa['verdict']=='PASS' and isa['hashes']['artifacts']['nro']==h and bank['status']=='PASS_PUBLISHED_PAYLOAD_REEXECUTED' and bank['nro']['sha256']==h
l=json.loads((P/'link-command.json').read_text());inputs=json.loads((P/'frozen-inputs.json').read_text());selected=json.loads((P/'selected-object.json').read_text());replacement={x['name']:x['after'] for x in selected}
for x in inputs:
 p=Path(x['path'])
 if p.suffix=='.o' and not p.name.startswith('code_'):
  p=Path(l['cwd'])/p.name;expected=replacement[p.name]['sha256'] if p.name in replacement else x['sha256']
 else:expected=x['sha256']
 assert sha(p)==expected,str(p);x.update(item(p))
assert len(inputs)==546
put('frozen-inputs.json',inputs)
for n in ['verification.json','review-final.txt','startup-review.txt','isa.json','bank-identity.json','startup-dossier.json','load-order-comparison.json','selected-object.json','link-command.json']:
 dst=O/'parent'/n;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(P/n,dst)
shutil.copy2(E/'compose-recipe.json',O/'recipe-at-preflight.json');recipe=json.loads((E/'compose-recipe.json').read_text())
cmd=l['command'].copy();B=Path('/mnt/v/masseffect/build/t1771-N03');T=Path('/tmp/me1-build/t1771-N03');target='N03-hle-indexed-ME1'
cmd=[f'-Wl,-Map,{B}/{target}.map' if x.startswith('-Wl,-Map,') else str(B/(target+'.elf')) if x==cmd[-1] else x for x in cmd]
put('link-command.json',{'cwd':str(T),'command':cmd,'executable_now':False,'condition':'Stage all 66 parent runtime objects from frozen inputs; substitute only E1 final declared delta after ready/banks/provenance checks; preserve response file and archive hashes.'})
repo='/home/icasula/e1-spin-fastpath/src'
def git(*args):return subprocess.check_output(['git','-C',repo,*args],text=True).strip()
put('preflight.json',{'task':'T1771','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'PARENT_AND_INPUTS_FROZEN_WAITING_E1_PACKAGE','composition_ready':False,'parent':v['artifacts'],'parent_evidence':[item(p) for p in (O/'parent').iterdir()],'input_recipe':item(E/'compose-recipe.json'),'recipe_snapshot':item(O/'recipe-at-preflight.json'),'objects_ready':recipe.get('objects_ready',False),'tests_pending':recipe.get('tests_pending',[]),'interface':'hle-indexed-133/compose-recipe.json; final delta schema pending E1','delta':'Only E1 final explicitly declared delta; not inferred from intermediate files','frozen_inputs':item(O/'frozen-inputs.json'),'input_count':546,'runtime_count':66,'corpus_count':466,'archive_count':14,'preserve':['N02 conditional counter dispatch_gen.o hash '+replacement['dispatch_gen.o']['sha256'],'N01 corpus unchanged','wrappers','renderer','driver','profiler','startup/UI'],'integration_reference':{'repository':repo,'ref':'integration/me1','commit':git('rev-parse','integration/me1'),'remote':git('ls-remote','origin','refs/heads/integration/me1'),'tree_status':git('status','--porcelain')},'commands':{'link':item(O/'link-command.json'),'post_link':['patch_replay_libgcc.py RAW FINAL','copy exact parent NACP','elf2nro FINAL NRO --nacp=NACP','scripts/check_nro.py NRO FINAL'],'publication':'verification.json and startup-dossier.json for parallel review/ISA'},'gates_before_link':['Final recipe objects_ready=true and explicit delta/object hashes','E1 approved banks bound to exact published executables and provider; do not repeat banks','Changed-object compile-wrapper receipt/source provenance and selected object hashes','Recheck all frozen unchanged inputs','Clean link with 554 ordered LOAD equal parent/133 after declared path normalization','check_nro and startup dossier versus parent/133; declare all differences'],'provenance':'PARTIAL_DIAGNOSTIC; inherited objects preserved by hash, not globally source-object accredited','gain':'Unknown; no physical gain measured','ftp':False,'full_compilation':False,'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']}})
print('N03_PREFLIGHT_FROZEN',len(inputs),'objects_ready',recipe.get('objects_ready',False))
