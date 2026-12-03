"""Reduce exact eight paired windows; SubmitFlip requests are not rendered FPS."""
from pathlib import Path
import importlib.util,json,statistics,sys,re
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2631'
def spread(v):return dict(n=len(v),mean=statistics.mean(v),median=statistics.median(v),sd=statistics.stdev(v),min=min(v),max=max(v))
spec=importlib.util.spec_from_file_location('reducer',O/'pair-run-0-off/analyze.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
windows=[]
for i in range(16):
 mode='off' if i%2==0 else 'on';d=O/f'pair-run-{i}-{mode}';r=json.loads((d/'result.json').read_text());assert r['failure'] is None
 rows=[json.loads(l) for l in (d/'snapshots.jsonl').read_text().splitlines()];by={x['label']:x for x in rows};w=mod.delta(by['window-1-start'],by['window-1-end']);w.update(index=i,mode=mode,clocks=[json.loads(l) for l in (d/'clocks.jsonl').read_text().splitlines()],perf_stderr=(d/'perf.stderr').read_text());assert len(w['clocks'])>0
 assert 'lost' not in w['perf_stderr'].lower() or not re.search(r'(?i)(?:lost\s*[:=]?\s*[1-9]|[1-9]\d*\s+(?:samples?\s+)?lost)',w['perf_stderr']),w['perf_stderr']
 windows.append(w)
pairs=[]
for a,b in zip(windows[::2],windows[1::2]):
 pairs.append(dict(pair=a['index']//2,main_cpu_ms_frame_off=a['cpu_ms_frame']['main'],main_cpu_ms_frame_on=b['cpu_ms_frame']['main'],cpu_reduction_percent=100*(1-b['cpu_ms_frame']['main']/a['cpu_ms_frame']['main']),submitflip_off=a['submitflip_s'],submitflip_on=b['submitflip_s'],submitflip_change_percent=100*(b['submitflip_s']/a['submitflip_s']-1)))
result=dict(task='T2631',status='MEASURED_NOT_ACCEPTED',windows=windows,pairs=pairs,paired_cpu_reduction_percent=spread([x['cpu_reduction_percent'] for x in pairs]),paired_submitflip_change_percent=spread([x['submitflip_change_percent'] for x in pairs]),limits=['SubmitFlip requests are not rendered FPS; Thor path has no real renderer.','Main thread is process PID; slot15 draw-submit identity needs sampled corroboration.','Read-only snapshots are sequential; boundary observer cost and DVFS retained.','No automatic acceptance: compare paired dispersion and clocks. No Switch extrapolation.','No per-call HLE/lookup rates: retired TLS counters unavailable, null is not zero.'])
(O/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k.startswith('paired_')},indent=2))
