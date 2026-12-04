"""Read-only prelink/session gate on original published E3 bank rows."""
import json,subprocess,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3209';G=['git','--git-dir='+str(R/'.git')];t=R/'out/t3179/test.json';spec=json.loads(t.read_text());run=Path(next(r['run'] for r in spec['results'] if r['mode']=='complete'));path=next(run.rglob('joint-main.jsonl'));rows=[json.loads(l) for l in path.read_text().splitlines()];cuts=[r for r in rows if r['kind']=='cut'];presents=[r for r in rows if r['kind']=='present'];writer=subprocess.check_output(G+['show','c9c22855:runtime/switch/source/t3161_joint.cpp'],text=True);errors=[]
if [r['cut'] for r in cuts]!=[0,1,2,3]:errors.append('three frames require C0...C3; published complete bank has '+str([r['cut'] for r in cuts]))
for p in presents:
 if len(p['admitted'])!=len(set(p['admitted'])):errors.append('duplicate admissions in presentation '+str(p['present_id']))
if not all(s in writer for s in ('lift_frame_begin(','lift_frame_cut(','lift_frame_end(')):errors.append('E3 writer does not carry E1 whole-frame collector hooks; must preserve them when adding E3 identity')
if not (R/'out/t3179/objects.json').exists():errors.append('final E3 object manifest not yet available')
result=dict(task='T3209',status='PRELINK_AND_FULL_SESSION_BLOCKED',overlay=json.loads((O/'overlay-handoff.json').read_text()),source_trace=str(path),source_trace_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),cut_ids=[r['cut'] for r in cuts],presentations=presents,blocking=errors,ELF=None,map=None,NRO=None,check_nro='NOT_RUN',full_session='NOT_ACCREDITED')
(O/'preflight.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status']);print('\n'.join(errors))
