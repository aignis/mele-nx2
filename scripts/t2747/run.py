"""Persistent serial eight-pair supervisor: never repeats an existing attempt."""
from pathlib import Path
import subprocess,sys,json,datetime,time,traceback,statistics,os,hashlib
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2747')
stamp=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def run():
 assert json.loads(Path('V:/masseffect/me1-sw2/out/t2737/supervisor.json').read_text())['state']=='COMPLETE', 'T2737 must complete first'
 assert Path('V:/masseffect/me1-sw2/out/t2737/evaluation.json').exists()
 adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
 guest=subprocess.check_output([adb,'-s','ff1a3e43','shell','ps','-A'],text=True);save('process-preflight.json',dict(utc=stamp(),guest=guest))
 assert not any(n in guest for n in ['lift-host','pad-input','pad-absent','simpleperf'])
 scope={};p=O/'pair-run-0-off/analyze.py';exec(compile(p.read_text().split("if __name__")[0],str(p),'exec'),scope)
 windows=[]
 for i in range(16):
  mode='on' if i%2 else 'off';d=O/f'pair-run-{i}-{mode}'
  assert not (d/'monitor.started').exists(),('Existing attempt: inspect before explicit recovery',i)
  with (d/'run.stdout').open('w') as out,(d/'run.stderr').open('w') as err:
   child=subprocess.Popen([sys.executable,str(d/'run.py')],stdout=out,stderr=err,cwd=W)
   while child.poll() is None:
    save('supervisor.json',dict(utc=stamp(),state='RUNNING',pid=os.getpid(),child=child.pid,run=i,mode=mode,completed=len(windows)));time.sleep(5)
   assert child.returncode==0,(i,child.returncode)
  result=json.loads((d/'result.json').read_text());proof=json.loads((d/'startup-proof.json').read_text());assert result['failure'] is None and not proof['fatal_lines']
  records=[json.loads(l) for l in (d/'snapshots.jsonl').read_text().splitlines()];by={x['label']:x for x in records};row=scope['delta'](by['window-1-start'],by['window-1-end']);row.update(mode=mode,run=i);windows.append(row);save('windows.json',windows)
  print('DONE',i,mode,row['cpu_ms_frame']['main'],flush=True)
 summary={m:scope['spread']([r['cpu_ms_frame']['main'] for r in windows if r['mode']==m]) for m in ['off','on']}
 for m in ['off','on']:summary[m]['median']=statistics.median(r['cpu_ms_frame']['main'] for r in windows if r['mode']==m)
 deltas=[100*(windows[i+1]['cpu_ms_frame']['main']/windows[i]['cpu_ms_frame']['main']-1) for i in range(0,16,2)]
 summary.update(paired_percent=deltas,paired_mean_percent=statistics.mean(deltas),paired_sd_points=statistics.stdev(deltas),median_delta_percent=100*(summary['on']['median']/summary['off']['median']-1),scope='DVFS; SubmitFlip requests not rendered FPS; renderer not linked; diagnostics OFF; no sampling')
 save('summary.json',summary);save('supervisor.json',dict(utc=stamp(),state='COMPLETE',completed=16,pid=os.getpid()));print('COMPLETE',json.dumps(summary),flush=True)
if __name__=='__main__':
 try:run()
 except BaseException:
  (O/'failure.txt').write_text(traceback.format_exc());save('supervisor.json',dict(utc=stamp(),state='FAILED',pid=os.getpid()));raise
