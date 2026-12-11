"""Receipt-selected original V2 rows plus V1 compatibility and object census."""
import importlib.util,json,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3195';O.mkdir(exist_ok=True)
s=importlib.util.spec_from_file_location('cp',W/'scripts/t3184/read.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
blob=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','e267140a:metadata/tasks/T3169/receipt.json']);receipt=json.loads(blob);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for obj in receipt['objects']:assert sha(obj['path'])==obj['sha256'] and sha(obj['receipt'])==obj['receipt_sha256']
for n,h in receipt['evidence'].items():assert sha(R/'out/t3169'/n)==h,n
runs=json.loads((R/'out/t3169/test.json').read_text())['results'];run=Path(next(r['run'] for r in runs if r['mode']=='complete'))
v2=m.run(run);assert v2['eligible'];c=v2['captures'][0];assert len(c['observed']['scopes'])==17 and c['total']==c['measured_delta']
range_scope=c['observed']['scopes']['range_preparation']
v1=m.run(R/'out/t3157/run-complete-98d91fb70e3b445caa513c2b40e35d61');assert v1['eligible'] and len(v1['captures'][0]['observed']['scopes'])==16
handoff=R/'out/t3183-build/handoff.json';e1=json.loads(handoff.read_text());e1objects=e1['objects'];e1objects=list(e1objects.values()) if isinstance(e1objects,dict) else e1objects
shared=[]
for obj in receipt['objects']:
 for x in e1objects:
  if x.get('member')==obj['member']:shared.append(dict(member=obj['member'],T3169=obj['sha256'],E1=x.get('sha256'),identical=obj['sha256']==x.get('sha256')))
from read import tail
ok=dict(selected_tickets=[102,103,104],events=[dict(kind='RV_FRAME',cut=0,sequence=0),dict(kind='DONE',ticket=102,sequence=1),dict(kind='RV_FRAME',cut=1,sequence=2),dict(kind='DONE',ticket=103,sequence=3),dict(kind='RV_FRAME',cut=2,sequence=4),dict(kind='DONE',ticket=104,sequence=5),dict(kind='RV_FRAME',cut=3,sequence=6)])
assert tail(ok)['valid']
for bad in [dict(ok,events=ok['events'][:-1]),dict(ok,events=ok['events'][1:])]:
 try:tail(bad)
 except ValueError:pass
 else:raise AssertionError('missing final/initial cut accepted')
result=dict(task='T3195',status='PASS_V2_V1_RECEIPTS_TAIL_GATE',V2=v2,V1=v1,range_preparation=range_scope,objects_verified=len(receipt['objects']),E1_handoff_sha256=sha(handoff),shared_objects=shared,tail_gate_synthetic=True,original_bank_cuts=3,missing='Original bank has three cuts, not C0...C3; no raw ordered DONE events to attest post-DONE cut. Require final event evidence.',closure='OPEN_PENDING_E4_WRITER')
(O/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(total=c['total'],range_preparation=range_scope,objects_verified=len(receipt['objects']),shared=shared),indent=2))

