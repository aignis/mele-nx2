from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2766';read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)];I=subprocess.check_output(G+['rev-parse','integration/me1'],text=True).strip()
i=read(O/'identity.json');v=read(O/'verification.json');delta=read(O/'delta.json');old=read(R/'out/t2745/calibration/identity.json')['selected'];isa=O/'isa/receipt.json';review=O/'review.json';qemu=O/'qemu.json'
for n,a in v['artifacts'].items():assert sha(O/n)==a['sha256']
for p,h in i['selected'].items():assert sha(p)==h
new=set(delta['replacements'].values());inherited={p:h for p,h in i['selected'].items()if p not in new};assert all(old.get(p)==h for p,h in inherited.items())
assert read(isa)['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED';r=read(review);assert r['status'].startswith('APPROVED');assert read(qemu)['status']=='PASS'
bindings=[]
for name in ['lift_overlay','lift_calibration_switch']:
 rec=read(O/'inputs'/(name+'.receipt.json'))
 for x in rec['sources']+rec['headers']:
  h=hashlib.sha256(subprocess.check_output(G+['show',I+':'+x['git_path']])).hexdigest();assert h==x['git_blob_sha256']==x['sha256_before']==x['sha256_after'];bindings.append(dict(path=x['git_path'],sha256=h))
usage=read(R/'out/t2759/receipt.json')['usage_and_restoration'];usage['status']='READY_FOR_E4_DIAGNOSTIC_DELIVERY';usage['visible_status']='Existing HUD prefix CAL displays OFF/rejected/armed/capturing/complete/incomplete/error even with monitor hidden; final persists after menu close and later marks. Complete is capture validity only; scene readiness NOT accredited.'
rec=dict(task='T2766',status='ELIGIBLE_DIAGNOSTIC_DELIVERY',eligible_for_upload=True,integration_commit=I,source_pin='388cf1b08e825c07774aac0740c6b9612b8f58f0',nro=str(O/'T2766-calibration-visible.nro'),artifacts=v['artifacts'],integration_blob_bindings=bindings,changed_objects=delta['replacements'],inherited_unchanged=inherited,layout_sha256=delta['layout_sha256'],retained_core_sha256=delta['retained_core_sha256'],gates=dict(link='PASS',check_nro='PASS',qemu=dict(path=str(qemu),sha256=sha(qemu)),review=dict(path=str(review),sha256=sha(review),author=r.get('author',r.get('reviewer','Codex child /root/t2745_review')),scope='Limited T2763 visible correction; prior composition review retained. No repeated complete review.'),isa=dict(path=str(isa),sha256=sha(isa),scope='Two changed inputs and relocated executable sections; baseline ISA retained')),usage_and_restoration=usage,recipe='python3 scripts/t2766/compose.py; python3 scripts/t2766/qemu.py; python3 scripts/t2766/isa.py',limits=['PARTIAL_DIAGNOSTIC inherited source-object provenance; no global provenance PASS','No physical display/readiness/performance claim; scene_ready=null','CP candidate not included; no FTP performed'])
(O/'receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print(rec['status'],rec['artifacts']['T2766-calibration-visible.nro']['sha256'])
