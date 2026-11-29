"""Run only inside the team's already acquired Thor reservation."""
from pathlib import Path
import argparse,hashlib,json,math,statistics,subprocess,time,shutil
import analyze
R=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--reservation-receipt',type=Path,required=True);a=p.parse_args();w=a.out.resolve()
assert a.reservation_receipt.is_file(),'Record existing shared reservation before launching'
shutil.copyfile(a.reservation_receipt,w/'reservation.json')
pr=json.loads((w/'preregistration.json').read_text())
for f,h in pr['pins'].items():assert analyze.sha(f)==h,f
rows=[]
def run(name,variant):
 time.sleep(pr['cooldown_seconds'])
 with (w/(name+'-driver.log')).open('w') as log:
  z=subprocess.run(['python3',str(R/'run.py'),'--out',str(w),'--attempt',name,'--seconds',str(pr['timeout_seconds']),'--aa','--variant',variant],stdout=log,stderr=subprocess.STDOUT)
 assert z.returncode==0,'Technical failure retained; no replacement: '+name
 row=analyze.analyze_run(w/name);row['variant']=variant;rows.append(row)
 (w/'runs.json').write_text(json.dumps(rows,indent=2)+'\n')
 assert row['functional'],'Functional failure: '+name
 print(name,variant,row['main_cpu_ms_per_flip'],row['process_cpu_ms_per_flip'],flush=True)
for i in range(1,9):run('aa%02d'%i,'control')
metrics={k:analyze.summary([r[k] for r in rows]) for k in ['main_cpu_seconds','process_cpu_seconds','wall_seconds']}
(w/'aa.json').write_text(json.dumps(metrics,indent=2)+'\n')
assert all(v['stable'] for v in metrics.values()),'Control84 AA unstable: stop before candidate'
for i in range(8):
 for variant in (['control','candidate'] if i%2==0 else ['candidate','control']):run('pair%02d%s'%(i+1,'A' if variant=='control' else 'B'),variant)
pairs=[]
for i in range(8):
 pair=rows[8+2*i:10+2*i];a,b=(next(r for r in pair if r['variant']=='control'),next(r for r in pair if r['variant']=='candidate'))
 pairs.append(dict(ratios={k:b[k]/a[k] for k in metrics},work_ratios={k:b['work'][k]/a['work'][k] for k in ['blocks_delta','pm4_bytes','pm4_buffers']},events_equal=a['work']['event_counts']==b['work']['event_counts'],checkpoints_equal=a['work']['checkpoints']==b['work']['checkpoints']))
comparison={}
for k in metrics:
 logs=[math.log(p['ratios'][k]) for p in pairs];mid=statistics.mean(logs);half=2.364624251*statistics.stdev(logs)/math.sqrt(8);gain=1-math.exp(mid);threshold=metrics[k]['G']
 comparison[k]=dict(ratio=math.exp(mid),CI95=[math.exp(mid-half),math.exp(mid+half)],reduction=gain,threshold=threshold,numerical_threshold_met=gain>=threshold)
result=dict(comparison=comparison,pairs=pairs,work_equivalence_certified=False,selection=False,limitations=pr['limits'],c_free_after=shutil.disk_usage('/mnt/c').free)
(w/'comparison.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(comparison,indent=2))
