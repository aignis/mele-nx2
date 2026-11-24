from pathlib import Path
import subprocess,os,signal,json,time,resource,hashlib
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
p=Path(__file__).resolve().parent
results=[]
for target in [-1,9,10]:
 for stop in [9,10,11]:
  d=p/f'gpu-target{target}-stop{stop}';d.mkdir(exist_ok=False)
  c=[str(p/'gpu-ablation'),'/home/icasula/e3-t5-f952-20261123/capture/generic-flip_001.me1cap',str(target),str(stop)]
  t=time.monotonic();proc=subprocess.Popen(c,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  timed=False
  try:o,e=proc.communicate(timeout=55)
  except subprocess.TimeoutExpired:
   timed=True;os.killpg(proc.pid,signal.SIGTERM)
   try:o,e=proc.communicate(timeout=5)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);o,e=proc.communicate()
  (d/'stdout.log').write_bytes(o);(d/'stderr.log').write_bytes(e)
  row={'target':target,'stop':stop,'exit_code':proc.returncode,'timeout':timed,'seconds':time.monotonic()-t,'command':c,'cwd':str(d),'files':[{'name':q.name,'bytes':q.stat().st_size,'sha256':hashlib.sha256(q.read_bytes()).hexdigest()} for q in d.glob('*.bin')]};results.append(row);(p/'gpu-results.json').write_text(json.dumps(results,indent=2));print('RUN',target,stop,'exit',proc.returncode,'time',round(row['seconds'],2),'dumps',len(row['files']),flush=True)
  if proc.returncode:
   print((o+e).decode(errors='replace')[-3500:],flush=True)
   # Do not force a rejected/invalid/timed-out variant; normal failure invalidates the bank.
   if target==-1:raise SystemExit(1)
   break
