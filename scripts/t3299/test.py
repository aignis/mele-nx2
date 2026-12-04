"""Cross-file rejection tests over selected-writer bank originals, no zero fill."""
import importlib.util,json,copy
from pathlib import Path
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3299');s=importlib.util.spec_from_file_location('r',W/'scripts/t3299/read.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
spec=json.loads((O/'normal/spec.json').read_text());result=[]
for name,key,change in [
 ('foreign-frame-capture','frame_trace',lambda r:r[1].update(capture=999)),
 ('frame-endpoint-frequency','frame_trace',lambda r:r[1]['threads'][0].update(frequency=1)),
 ('frame-main-ticks','frame_trace',lambda r:r[1]['threads'][0].update(ticks=999)),
 ('frame-session-run','frame_trace',lambda r:r[0].update(run='b'*32)),
 ('joint-generation','joint_trace',lambda r:r[1].update(generation=2)),
 ('joint-lost','joint_trace',lambda r:r[-1].update(loss=1)),
 ('joint-missing-tail-contract','joint_trace',lambda r:r[-1].pop('post_done_cut')),
]:
 raw=m.rows(spec[key]);change(raw);p=O/(name+'.jsonl');p.write_text(''.join(json.dumps(r)+'\n'for r in raw));q=dict(spec);q[key]=str(p);r=m.read(q);assert not r['core_complete'] and not r['complete'],name;result.append(dict(case=name,issues=r['issues']))
p=O/'normal/result.json';r=json.loads(p.read_text());assert len(r['frames'])==3 and all(f['cp_cpu_ns']>0 for f in r['frames']);assert r['frames'][0]['presentation']['admitted_not_waited']==[202]
# Removing a CPU endpoint never produces a zero-valued replacement.
raw=m.rows(spec['frame_trace']);raw[1]['threads'][0].pop('ticks');p=O/'missing-ticks.jsonl';p.write_text(''.join(json.dumps(r)+'\n'for r in raw));q=dict(spec,frame_trace=str(p));r=m.read(q);assert not r['core_complete'] and r['frames']==[]
result.append(dict(case='missing-ticks',issues=r['issues']))
(O/'negative.json').write_text(json.dumps(result,indent=2));print('PASS eight incoherent/missing original-record rejections')
