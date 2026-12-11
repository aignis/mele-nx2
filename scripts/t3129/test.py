"""Reuse frozen QEMU T3116 outputs; loss case is a labeled synthetic mutation."""
from pathlib import Path
import json,hashlib,copy,subprocess
from analyze import analyze,run
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3129';O.mkdir(exist_ok=True);bank=json.loads((R/'out/t3116/test.json').read_text());results={}
for row in bank['rows']:
 if row['mode']=='off':continue
 p=Path(row['evidence']);assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'];d=json.loads(p.read_text());a=analyze(d);results[row['mode']]=a
cross=results['crossframe'];assert cross['total']['unique_tickets']==1 and cross['total']['cpu_ns']==10 and cross['total']['wall_ns']==20
assert len(cross['cross_frame_intervals'])==1 and cross['cross_frame_intervals'][0]['known_cpu_ns']==10
assert sum(f['resumed_cpu_ns'] for f in cross['frames'])==0
assert sum(t['known_cpu_ns'] for t in cross['tickets'])==10
assert len(cross['tickets'])==1 and cross['tickets'][0]['first_frame']==0 and cross['tickets'][0]['last_frame']==1
cut=results['cut_foreign'];assert not cut['complete'] and cut['issues'][0]['open'] and cut['tickets'][0]['cpu_ns'] is None
for mode in ['failure_start','failure_end','unknown']:assert not results[mode]['tickets'][0]['complete']
for mode in ['suspend','nested','nested_yield']:assert results[mode]['complete'] and len(results[mode]['tickets'])==2
row=next(r for r in bank['rows'] if r['mode']=='crossframe');d=json.loads(Path(row['evidence']).read_text());loss=copy.deepcopy(d);loss['loss']=True;a=analyze(loss);assert not a['complete'] and a['total']['cpu_ns'] is None and not a['tickets'][0]['complete'];results['synthetic_loss']=a
# Directory example uses one exact bank file, and the public CLI.
example=O/'example-run';example.mkdir(exist_ok=True);(example/'crossframe.segments.json').write_bytes(Path(row['evidence']).read_bytes())
cmd=['python3',str(Path(__file__).with_name('analyze.py')),str(example),str(O/'example.json')];subprocess.run(cmd,check=True)
assert run(example)['captures'][0]['total']['cpu_ns']==10
bad=copy.deepcopy(d);bad['segments'].append(bad['segments'][0])
try:analyze(bad)
except ValueError:pass
else:raise AssertionError('duplicate interval accepted')
(O/'cases.json').write_text(json.dumps(results,indent=2));(O/'receipt.json').write_text(json.dumps(dict(task='T3129',status='PASS',bank='out/t3116/test.json',bank_sha256=hashlib.sha256((R/'out/t3116/test.json').read_bytes()).hexdigest(),cases=list(results),crossframe=dict(unique_tickets=1,cpu_ns=10,wall_ns=20,frame_span=[0,1],per_frame_split='unavailable; interval counted once separately'),command=cmd,limits=['Reused QEMU evidence; no new QEMU execution or physical capture','Loss tested by explicit synthetic mutation of bank case; no producer overflow claim']),indent=2));print('PASS 9 frozen QEMU cases + synthetic loss + duplicate rejection + directory CLI')
