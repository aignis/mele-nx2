import json,hashlib,subprocess,datetime,os
from pathlib import Path
root=Path('/mnt/v/masseffect/me1-sw2'); repo=Path('/home/icasula/e1-spin-fastpath/src')
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
for folder in ['139-no-stack-dmb','140-no-corpus-dmb']:
 od=root/'out'/folder
 vf=od/'verification.json'
 assert vf.exists(),str(vf)
 v=json.loads(vf.read_text()); m=json.loads((od/'base-133-manifest.json').read_text('utf-8-sig'))
 recipe=root/json.loads((od/'preflight.json').read_text('utf-8-sig'))['input_recipe']['path']
 r=json.loads(recipe.read_text('utf-8-sig'))
 transformed=json.loads((root/r['object_package']['transform_receipts_path']).read_text())['transformed_objects']
 touched={e['object'] for e in transformed}
 for c in m['corpus_objects_466']:
  if c['name'] not in touched: assert sha(c['path'])==c['sha256']
 v['checks']['untouched_corpus_hashes']='PASS'
 v['input_recipe']={'path':str(recipe.relative_to(root)),'sha256':sha(recipe)}
 v['integration_reference']={'repository':str(repo),'ref':'integration/me1','commit':subprocess.check_output(['git','-C',str(repo),'rev-parse','integration/me1'],text=True).strip(),'method':'exact frozen 133 effective link template and inputs; no source compilation'}
 v['thor_protocol']={'text':'out/t976/PROTOCOL.txt','normative':'out/t976/protocol.json','latest_AA_policy':'out/thor-frame-aa-20261129/preregistration.json','requirements':['Existing authorized ADB and deployed guest/resources; no installation performed','New complete AA calibration, frozen identity/policy/hash and thermal state','Exact principal thread lifetime CPU boundaries 30->150; sealed capture, no guest fault','8 candidate pairs AB/BA repeated four times; isolated run, no concurrent benchmark/profiler/debugger','CPU ratio and paired CI must satisfy frozen G=max(0.15,3*N); bank result is not Switch FPS','No game/menu controller injection accreditation provided by this offline protocol']}
 v['upload_blockers']=['parallel review pending','incremental ISA pending','defensible >=5% estimate pending','quota selection and delivery authorization pending']
 v['preserved_archives_manifest']='out/'+folder+'/link-inputs/preserved-archives.json'
 vf.write_text(json.dumps(v,indent=2))
 print(folder,v['artifacts']['nro']['sha256'],flush=True)
