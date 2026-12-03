"""Run alternating windows sequentially; stop on first failed functional gate."""
from pathlib import Path
import subprocess,sys,json,statistics
R=Path('V:/masseffect/me1-sw2/out/t2555-thor-c-emitter');A=Path('V:/masseffect/me1-sw2/out/t2438-thor2/candidate/analyze.py');scope={};exec(compile(A.read_text().split("if __name__")[0],str(A),'exec'),scope)
results=[]
for i in range(6):
 mode='on' if i%2 else 'off';d=R/('run-'+str(i)+'-'+mode)
 print('START',i,mode,flush=True)
 with (d/'run.stdout').open('w')as out,(d/'run.stderr').open('w')as err:p=subprocess.run([sys.executable,str(d/'run.py')],stdout=out,stderr=err)
 assert p.returncode==0,(i,(d/'run.stderr').read_text(),(d/'run.stdout').read_text()[-2000:])
 records=[json.loads(l)for l in (d/'snapshots.jsonl').read_text().splitlines()];by={x['label']:x for x in records};row=scope['delta'](by['window-1-start'],by['window-1-end']);row.update(mode=mode,run=i);results.append(row)
 (R/'windows.json').write_text(json.dumps(results,indent=2));print('DONE',i,mode,row['submitflip_s'],row['cpu_ms_frame']['main'],flush=True)
summary={m:{'submitflip_s':scope['spread']([r['submitflip_s']for r in results if r['mode']==m]),'main_cpu_ms_frame':scope['spread']([r['cpu_ms_frame']['main']for r in results if r['mode']==m])}for m in ['off','on']}
summary['delta_submitflip_percent']=100*(summary['on']['submitflip_s']['mean']/summary['off']['submitflip_s']['mean']-1)
(R/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)
