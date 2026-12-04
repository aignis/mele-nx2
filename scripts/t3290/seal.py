from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3290');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=O/'verdict.json';v=json.loads(p.read_text());s=O/'selection.json';selection=json.loads(s.read_text());assert v['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA';assert selection['status']=='PASS_SELECTED_OBJECT_HASHES_AND_THREE_NEW_LAYOUT_CONSUMERS'
assert len(v['snapshots_consumers'])==3
for row in selection['objects']:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
for artifact in v['artifacts']:assert sha(artifact['path'])==artifact['sha256']
v['selection_report']=str(s);v['selection_report_sha256']=sha(s);v['review_handoff_sha256']=selection['review_handoff_sha256'];p.write_text(json.dumps(v,indent=2))
r=W/'metadata/tasks/T3290/receipt.json';receipt=json.loads(r.read_text());receipt.update(verdict_sha256=sha(p),selection_report=str(s),selection_report_sha256=sha(s),snapshots_consumers=v['snapshots_consumers'],executable_contributions=sum(len(row['spans'])for row in v['audited']));r.write_text(json.dumps(receipt,indent=2));print('SEALED',receipt['audited_objects_members'],'objects/members',receipt['executable_contributions'],'executable spans',receipt['unchanged_loads'],'unchanged LOADs')
