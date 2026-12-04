"""Bind final ISA result to immutable T3290 and published T3336 selection."""
import json,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3341';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
expected=json.loads(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','466cf3c7:metadata/tasks/T3290/receipt.json']))
assert sha(R/'out/t3290/verdict.json')==expected['verdict_sha256']
v=json.loads((O/'verdict.json').read_text());assert v['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA';d=json.loads((R/'out/t3336/delivery.json').read_text());assert sha(d['selection'])==d['selection_sha256']
for artifact in v['artifacts']:assert sha(artifact['path'])==artifact['sha256']
for r in v['audited']:
 for key in ['input_proof','linked_proof']:
  q=r.get(key)
  if q:assert sha(q['report'])==q['sha256']
v.update(reference_commit='466cf3c7',selection=d['selection'],selection_sha256=d['selection_sha256'],delivery_sha256=sha(R/'out/t3336/delivery.json'),executable_contributions=sum(len(r['spans'])for r in v['audited']),input_proofs_reused=sum('reused_from'in r['input_proof']for r in v['audited']))
(O/'verdict.json').write_text(json.dumps(v,indent=2));p=W/'metadata/tasks/T3341/receipt.json';receipt=json.loads(p.read_text());receipt.update(verdict='out/t3341/verdict.json',verdict_sha256=sha(O/'verdict.json'),executable_contributions=v['executable_contributions'],input_proofs_reused=v['input_proofs_reused'],reference_commit='466cf3c7',selection_sha256=v['selection_sha256']);p.write_text(json.dumps(receipt,indent=2));print('SEALED',v['changed_inputs'],'LOADs',len(v['audited']),'objects/members',v['executable_contributions'],'executable spans',v['input_proofs_reused'],'reused input proofs')
