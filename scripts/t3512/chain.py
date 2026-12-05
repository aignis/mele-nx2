"""Run frozen AB/BA legs serially; no automatic retry of failed windows."""
from pathlib import Path
import subprocess,sys,json,datetime,statistics,hashlib
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t3512';plan=json.loads((O/'pair-plan.json').read_text())['plan']
def status(**kw):(O/'supervisor.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),**kw),indent=2))
try:
 for row in plan:
  d=O/row['directory'];status(state='RUNNING',**row)
  if (d/'result.json').exists():assert json.loads((d/'result.json').read_text())['failure'] is None
  else:
   assert not (d/'monitor.started').exists(),'Attempt interrupted; explicit recovery required'
   with (d/'chain.stdout').open('w') as out,(d/'chain.stderr').open('w') as err:subprocess.run([sys.executable,str(d/'run.py')],stdout=out,stderr=err,check=True,timeout=1400)
  subprocess.run([sys.executable,str(d/'analyze.py'),str(d)],check=True,stdout=(d/'analyze.stdout').open('w'))
 windows=[]
 for row in plan:
  d=O/row['directory'];j=json.loads((d/'results.json').read_text());v=j['windows'][0]['cpu_ms_frame']['main'];windows.append(dict(**row,principal_ms_publication=v))
 vals={mode:[x['principal_ms_publication'] for x in windows if x['mode']==mode] for mode in ['off','on']}
 modes={m:dict(mean=statistics.mean(v),median=statistics.median(v),sd=statistics.stdev(v),cv_percent=100*statistics.stdev(v)/statistics.mean(v),values=v) for m,v in vals.items()}
 paired=[]
 for i in range(0,16,2):
  a,b=windows[i:i+2];off,on=(a,b) if a['mode']=='off' else (b,a);paired.append(100*(on['principal_ms_publication']/off['principal_ms_publication']-1))
 mean=statistics.mean(paired);sd=statistics.stdev(paired);ci=[mean-2.3646242516*sd/(8**.5),mean+2.3646242516*sd/(8**.5)];accept=ci[1]<0
 result=dict(task='T3513',status='COMPLETE_8_AB_BA_PAIRS',modes=modes,paired_percent=paired,paired_mean_percent=mean,paired_sd_points=sd,CI95_percent=ci,optimization_accepted=accept,console_recommended=accept,windows=windows,limits=['Thor CPU ms per SubmitFlip publication; no Switch renderer or new-frame claim','DVFS observed rather than fixed; descriptive paired Student interval','Reduction only accepted if interval entirely below zero'])
 (O/'evaluation.json').write_text(json.dumps(result,indent=2))
 status(state='COMPLETE',paired_mean_percent=mean,CI95_percent=ci,console_recommended=accept)
 print(json.dumps(result),flush=True)
except BaseException as e:status(state='FAILED',error=repr(e));raise
