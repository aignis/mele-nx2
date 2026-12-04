"""Seal ISA and visual receipts to the immutable parent boundary and exact final SHA."""
import json,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3369';G=['git','--git-dir='+str(R/'.git')]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
parent=json.loads(subprocess.check_output(G+['show','df5dc60c:metadata/tasks/T3341/receipt.json']));assert sha(R/'out/t3341/verdict.json')==parent['verdict_sha256']
v=load(O/'verdict.json');d=load(R/'out/t3350/delivery.json');visual=load(O/'visual-receipt.json');assert v['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA';assert visual['nro_sha256']==v['nro_sha256']=='d5d29563c641d1551f4bbf018ad3fe69e37783a2a28827657a6d774a11b61f16';assert sha(d['selection'])==d['selection_sha256']
for artifact in v['artifacts']:assert sha(artifact['path'])==artifact['sha256']
for r in v['audited']:
 for key in ['input_proof','linked_proof']:
  q=r.get(key)
  if q:
   assert sha(q['report'])==q['sha256'];p=load(q['report']);assert not p['prohibited']and not p['observed_sme_sve']
v.update(reference_commit='df5dc60c',selection=d['selection'],selection_sha256=d['selection_sha256'],delivery_sha256=sha(R/'out/t3350/delivery.json'),executable_contributions=sum(len(r['spans'])for r in v['audited']),input_proofs_reused=sum('reused_from'in r['input_proof']for r in v['audited']))
(O/'verdict.json').write_text(json.dumps(v,indent=2))
receipt=dict(task='T3369',status='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA',nro_sha256=v['nro_sha256'],repository_commit=subprocess.check_output(G+['rev-parse','e2/t3369-isa-visual'],text=True).strip(),selection_sha256=v['selection_sha256'],parent_verdict_sha256=sha(R/'out/t3341/verdict.json'),verdict_sha256=sha(O/'verdict.json'),visual_receipt_sha256=sha(O/'visual-receipt.json'),changed_inputs=v['changed_inputs'],audited_objects_members=len(v['audited']),retained_archive_members=len(v['retained_archive_members']),unchanged_loads=v['unchanged_loads'],executable_contributions=v['executable_contributions'],input_proofs_reused=v['input_proofs_reused'],artifacts=v['artifacts'],visual_status=visual['status'],new_scene_message_legibility_accredited=False,physical_execution=False,global_accepted=False,limits=v['limits']+visual['limits'])
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps({k:receipt[k]for k in ['status','changed_inputs','audited_objects_members','retained_archive_members','unchanged_loads','executable_contributions','input_proofs_reused','new_scene_message_legibility_accredited']},indent=2))
