"""Reduce 16 preserved windows; label Thor submission CPU separately from physical CP."""
from pathlib import Path
import sys,json,statistics,hashlib,datetime
O=Path(sys.argv[1]);scope={};A=O/'pair-run-0-off/analyze.py';exec(compile(A.read_text().split('if __name__')[0],str(A),'exec'),scope)
windows=[];evidence={}
for i in range(16):
 mode='on' if i%2 else 'off';d=O/f'pair-run-{i}-{mode}';result=json.loads((d/'result.json').read_text());proof=json.loads((d/'startup-proof.json').read_text());assert result['failure'] is None and not proof['fatal_lines']
 records=[json.loads(l)for l in (d/'snapshots.jsonl').read_text().splitlines()];by={x['label']:x for x in records};assert by['stabilization-end']['host_monotonic']-by['stabilization-start']['host_monotonic']>=30
 assert len({json.dumps(x['witness']['transform_hex']) for x in records})==1
 w=scope['delta'](by['window-1-start'],by['window-1-end']);w.update(mode=mode,run=i);windows.append(w)
 evidence[str(i)]={n:hashlib.sha256((d/n).read_bytes()).hexdigest() for n in ['result.json','startup-proof.json','snapshots.jsonl','clocks.jsonl','thor-manifest.json']}
summary={}
for metric,role in [('principal','main'),('thor_submission_thread','draw-submit')]:
 modes={}
 for mode in ['off','on']:
  v=[r['cpu_ms_frame'][role] for r in windows if r['mode']==mode];med=statistics.median(v);modes[mode]=dict(scope['spread'](v),median=med,mad=statistics.median(abs(x-med)for x in v),values=v)
 paired=[100*(windows[i+1]['cpu_ms_frame'][role]/windows[i]['cpu_ms_frame'][role]-1)for i in range(0,16,2)]
 mean=statistics.mean(paired);sd=statistics.stdev(paired);delta=100*(modes['on']['median']/modes['off']['median']-1);ci=[mean-2.3646242516*sd/(8**.5),mean+2.3646242516*sd/(8**.5)]
 summary[metric]=dict(modes=modes,median_delta_percent=delta,paired_percent=paired,paired_mean_percent=mean,paired_sd_points=sd,paired_95CI_percent=ci,interpretation='No automatic optimization acceptance; compare effect with variation; DVFS applies')
x=dict(task=O.name.upper(),status='COMPLETE_8_PAIRS',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),metrics=summary,windows=windows,evidence=evidence,limits=['CPU ms per SubmitFlip request, not rendered frame','Thor renderer and GPU/physical CP not linked; slot15 is submission thread CPU','DVFS; paired CI is descriptive and cannot remove thermal or frequency confounding','T2809: Thor mathematical calls still resolve by name, unlike accepted Switch direct-ID math dispatch. This bank does not reproduce that Switch route; Thor CPU results cannot establish a Switch improvement or its magnitude. Bank correction remains a separate validation change.','No simpleperf; GFX_DIAG=0; typed state and exact transform invariant'],optimization_accepted=False)
(O/'evaluation.json').write_text(json.dumps(x,indent=2)+'\n')
print(json.dumps({k:{a:v for a,v in m.items() if a not in ['modes','paired_percent']} for k,m in summary.items()}),flush=True)
