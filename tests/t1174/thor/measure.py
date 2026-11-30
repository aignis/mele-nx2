"""Serial fixed-policy AA and eight AB/BA pairs for OFF, core and prefix."""
from pathlib import Path
import json,subprocess,shutil,time,math,statistics,sys
import analyze,finalize,equivalence
T=Path(__file__).resolve().parent;R=T.parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1174/thor-batch2');build=json.loads((W/'build.json').read_text());base=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/thor-frame-aa-20261129/preregistration.json').read_text())
assert json.loads((W/'native-validation.json').read_text())['status']=='PASS'
results=[]
def run(d,name,variant):
 time.sleep(base['cooldown_seconds'])
 with (d/(name+'-driver.log')).open('w') as f:z=subprocess.run(['python3',str(T/'run.py'),'--out',str(d),'--attempt',name,'--seconds',str(base['timeout_seconds']),'--aa','--variant',variant],stdout=f,stderr=subprocess.STDOUT)
 assert z.returncode==0,'technical failure '+str(d/name)
 row=analyze.analyze_run(d/name);row['variant']=variant
 (d/(name+'-analysis.json')).write_text(json.dumps(row,indent=2))
 assert row['functional'],'functional failure '+str(d/name)
 dev=d/name/'device';shutil.copyfile(dev/'startup.log',dev/'qemu.log');finalize.finalize(dev)
 print(d.name,name,variant,round(row['main_cpu_ms_per_flip'],3),round(row['process_cpu_ms_per_flip'],3),flush=True)
 return row
for label,an,bn in [('off','reference','off'),('core','off','core'),('prefix','off','prefix')]:
 d=W/label;d.mkdir(exist_ok=False);pr=dict(base);pr['variants']={k:build['variants'][v] for k,v in [('control',an),('candidate',bn)]};pr['pins']={str(p):analyze.sha(p) for p in T.glob('*') if p.is_file()};pr['task']='T1174 (medici?n lote congelado)';pr['combination']=dict(control=an,candidate=bn,access='dmb',batch='34ed75a7',bank='85863e1b');pr['limits']=base['limits']+['Current comparison '+an+' versus '+bn+'; historical calibration is not reused.','Eight alternating AB/BA pairs; no selective replacement. Fresh AA before each comparison.','Native canonical T1178 adaptation of84; mock flips and work diagnostics cannot certify identical CPU work.'];(d/'preregistration.json').write_text(json.dumps(pr,indent=2))
 # Gate each path before the calibration; retain both attempts if the same path fails twice.
 for variant in ['control','candidate']:
  for attempt in range(2):
   try:run(d,'gate'+variant+str(attempt+1),variant);break
   except Exception as e:
    (d/('failure-'+variant+str(attempt+1)+'.txt')).write_text(repr(e))
    if attempt:raise
 rows=[run(d,'aa%02d'%(i+1),'control') for i in range(8)]
 metrics={k:analyze.summary([r[k] for r in rows]) for k in ['main_cpu_seconds','process_cpu_seconds','wall_seconds']};(d/'aa.json').write_text(json.dumps(metrics,indent=2));assert all(v['stable'] for v in metrics.values()),'AA unstable: '+label
 pairs=[]
 for i in range(8):
  pair={}
  for variant in (['control','candidate'] if i%2==0 else ['candidate','control']):
   name='pair%02d%s'%(i+1,'A' if variant=='control' else 'B');pair[variant]=run(d,name,variant)
  a,b=pair['control'],pair['candidate'];diag=equivalence.compare(d/a['run']/'device',d/b['run']/'device')
  pairs.append(dict(ratios={k:b[k]/a[k] for k in metrics},work_ratios={k:b['work'][k]/a['work'][k] for k in ['blocks_delta','pm4_bytes','pm4_buffers']},events_equal=a['work']['event_counts']==b['work']['event_counts'],checkpoints_equal=a['work']['checkpoints']==b['work']['checkpoints'],signature=diag))
  (d/'pairs.json').write_text(json.dumps(pairs,indent=2))
 comparison={}
 for k in metrics:
  logs=[math.log(p['ratios'][k]) for p in pairs];mid=statistics.mean(logs);half=2.364624251*statistics.stdev(logs)/math.sqrt(8);gain=1-math.exp(mid)
  comparison[k]=dict(ratio=math.exp(mid),CI95=[math.exp(mid-half),math.exp(mid+half)],reduction=gain,threshold=metrics[k]['G'],numerical_threshold_met=gain>=metrics[k]['G'])
 result=dict(combination=pr['combination'],comparison=comparison,work_equivalence_certified=False,selection=False,limits=pr['limits']);(d/'comparison.json').write_text(json.dumps(result,indent=2));results.append(result);(W/'comparison.json').write_text(json.dumps(results,indent=2));print(label,'COMPLETE',comparison,flush=True)
