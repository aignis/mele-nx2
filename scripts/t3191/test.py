import json,copy,hashlib
from pathlib import Path
import read as m
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3191';O.mkdir(exist_ok=True)
spec=R/'out/t3187/result.json';path=Path(json.loads(spec.read_text())['trace']);r=m.read(path)
a,b,missing=r['frames'];assert (a['wall_ns'],a['main_cpu_ns'],a['wait_nonexecuting_ns']['ticket'],a['wait_nonexecuting_ns']['lock'],a['unattributed_nonexecuting_ns'])==(50,10,8,24,8)
assert (b['wall_ns'],b['main_cpu_ns'],b['wait_nonexecuting_ns']['ticket'],b['wait_nonexecuting_ns']['lock'],b['unattributed_nonexecuting_ns'])==(50,10,15,18,7)
assert [t['cpu_ns'] for t in a['thread_cpu']]==[10,40]
assert [t['cpu_ns'] for t in b['thread_cpu']]==[10,20,15]
assert not missing['complete'] and not r['complete']
negative=[]
for name in ('missing_exit','kernel_error','frequency_change','generation_change'):
 p=R/'out/t3187'/(name+'.jsonl');q=m.read(p);assert not all(f['complete'] for f in q['frames'][:2]),name;negative.append(dict(case=name,result=q))
(O/'result.json').write_text(json.dumps(r,indent=2)+'\n');(O/'negative.json').write_text(json.dumps(negative,indent=2)+'\n')
(O/'receipt.json').write_text(json.dumps(dict(task='T3191',status='PASS_ORIGINAL_ROWS_TWO_FRAMES_THIRD_MISSING',summary_sha256=hashlib.sha256(spec.read_bytes()).hexdigest(),source_scope=json.loads(spec.read_text())['scope'],trace_sha256=r['trace_sha256'],reader_sha256=hashlib.sha256(m.p.read_bytes()).hexdigest()),indent=2)+'\n')
print('PASS original intervals: main10/10ns; waits32/33ns; rest8/7ns; threads10+40 and10+20+15; C3 missing; four negative traces')
