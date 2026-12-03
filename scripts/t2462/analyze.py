"""Read only preserved T2458 evidence; never promotes an attempt to PASS."""
from pathlib import Path
import json,struct,math,hashlib,sys
R=Path(sys.argv[1]) if len(sys.argv)>1 else Path('V:/masseffect/me1-sw2/out/t2458')
O=Path(sys.argv[2]) if len(sys.argv)>2 else Path('V:/masseffect/me1-sw2/out/t2462');O.mkdir(parents=True,exist_ok=True)
xyz=lambda w:struct.unpack('<fff',bytes.fromhex(w['transform_hex'])[:12])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
result=dict(task='T2462',classification='MEASUREMENT_WINDOW_OMITS_ONSET',historical_acceptance='UNCHANGED_NO_RETROACTIVE_PASS',movement_threshold=1.0,attempts={},evidence={})
for g in ['game2','game3']:
 root=R/g;attempt=json.loads((root/'result.json').read_text());initial=attempt['readings'][0]
 rows=[json.loads(l) for l in (root/'active-snapshots.jsonl').read_text().splitlines()]
 pads=[json.loads(l) for l in (root/'device/active-pad.jsonl').read_text().splitlines()]
 identity=tuple(initial[k] for k in ['world','controller','pawn'])
 assert all(tuple(x['witness'][k] for k in ['world','controller','pawn'])==identity and x['witness']['property_metadata_checked'] for x in rows)
 phases={}
 for i,phase in enumerate(['left','neutral-after-left','right','neutral-after-right'],1):
  group=[x for x in rows if x['phase']==phase];p=[x for x in pads if x['phase']==i]
  expected=0 if i==1 else 255 if i==3 else 128
  assert all(x['lx']==expected and x['returned_buffer_verified'] and x['buttons']==0 for x in p)
  assert all(x['pad']['lx']==expected and x['pad']['returned_buffer_verified'] and x['pad']['successful_reads']>0 for x in group)
  steps=[math.dist(xyz(a['witness']),xyz(b['witness'])) for a,b in zip(group,group[1:])]
  phases[phase]=dict(samples=len(group),successful_hle_reads=sum(x['pad']['successful_reads'] for x in group),first=xyz(group[0]['witness']),last=xyz(group[-1]['witness']),endpoint_distance=math.dist(xyz(group[0]['witness']),xyz(group[-1]['witness'])),path_length=sum(steps),moving_sample_intervals=sum(d>0 for d in steps),frames=group[-1]['counters']['vo_flips']-group[0]['counters']['vo_flips'],first_delivered_us=p[0]['elapsed_us'],last_delivered_us=p[-1]['elapsed_us'])
 left=next(x for x in rows if x['phase']=='left')
 result['attempts'][g]=dict(initial=xyz(initial),identity=identity,typed_identity_constant=True,initial_to_first_left=math.dist(xyz(initial),xyz(left['witness'])),initial_to_last_left=math.dist(xyz(initial),phases['left']['last']),phases=phases,causal_limit='No preserved snapshot immediately before arm with frame/time boundary; initial proof precedes uploads. Initial-to-left displacement is evidence of omitted motion, not retrospective route PASS.',route_limit='Both directions plateau at repeatable endpoints; collision/route limit is plausible, geometry not observed.')
 for name in ['result.json','active-snapshots.jsonl','device/active-pad.jsonl']:result['evidence'][str((root/name).relative_to(R))]=sha(root/name)
repeat=json.loads((R/'repeat-result.json').read_text());assert math.isclose(repeat['phases']['left']['distance_between_samples'],result['attempts']['game3']['phases']['left']['endpoint_distance'])
result['evidence']['repeat-result.json']=sha(R/'repeat-result.json')
(O/'diagnosis.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({g:{k:v for k,v in a.items() if k in ['initial_to_first_left','initial_to_last_left']} for g,a in result['attempts'].items()}))
