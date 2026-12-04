"""Bind T3164 result to T3161 original rows and handoff, replay rejection cases."""
import copy,hashlib,json
from pathlib import Path
import read as m
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3164';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
summary=R/'out/t3161-joint/result.json';result=json.loads(summary.read_text());trace=Path(result['trace']);handoff=R/'out/t3161-joint-build/handoff.json';h=json.loads(handoff.read_text())
for obj in h['objects']:
    assert sha(obj['path'])==obj['sha256']
    assert sha(obj['receipt'])==obj['receipt_sha256']
assert h['control']['sha256']=='ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632'
r=m.read(trace)
assert len(r['intervals'])==1 and len(r['ambiguous_edges'])==1
v=r['intervals'][0]
assert (v['start_cut'],v['end_cut'],v['present_id'],v['admitted_tickets'],v['waited_tickets'],v['main_cpu_ticks'],v['main_cpu_ns'],v['wall_ns'])==('1','2',2,[1,2],[2],50,50,1000)
assert len(r['unmapped_presentations'])==1 and r['unmapped_presentations'][0]['present_id']==3
assert not r['joint_session_eligible'] and not r['session_identity_complete']
rows=[json.loads(l) for l in trace.read_text().splitlines()];checks=[]
def reject(label,fn):
    bad=copy.deepcopy(rows);fn(bad);p=O/(label+'.jsonl');p.write_text(''.join(json.dumps(x)+'\n' for x in bad))
    try:m.read(p)
    except (ValueError,KeyError,TypeError) as e:checks.append(dict(case=label,reason=str(e)));return
    raise AssertionError(label)
reject('missing-endpoint',lambda x:x.pop(1))
reject('handle',lambda x:x[2].update(handle=8))
reject('frequency',lambda x:x[2].update(frequency=999))
reject('endpoint-error',lambda x:x[2].update(rc=1))
reject('admitted-overflow',lambda x:x[3].update(admitted_overflow=1))
reject('waited-overflow',lambda x:x[3].update(waited_overflow=1))
reject('generation',lambda x:x[2].update(generation=2))
reject('loss',lambda x:x[-1].update(loss=1))
(O/'result.json').write_text(json.dumps(r,indent=2)+'\n')
(O/'receipt.json').write_text(json.dumps(dict(task='T3164',status='PASS_LOCAL_READER_NOT_FINAL_SESSION',summary=str(summary),summary_sha256=sha(summary),trace=str(trace),trace_sha256=sha(trace),handoff=str(handoff),handoff_sha256=sha(handoff),handoff_status=h['status'],objects_verified=len(h['objects']),result_sha256=sha(O/'result.json'),one_delta=True,checks=checks,missing=['capture hook composition','build/run/mark timestamp binding','final full-session bank and reader','gameplay status image']),indent=2)+'\n')
print('PASS original QEMU: one 50-tick main delta; admit[1,2], wait[2]; eight rejections; five handoff objects verified')
