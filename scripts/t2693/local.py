"""Reduce local self samples separately from whole-game thread timing."""
from pathlib import Path
import subprocess,json,csv,re,statistics
R=Path('V:/masseffect/me1-sw2/out/t2693-final');windows=json.loads((R/'windows.json').read_text());result=[]
adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
for row in windows:
 i=row['run'];mode=row['mode'];d=R/('pair-run-'+str(i)+'-'+mode)
 if not (d/'self-report.csv').exists():
  remote=(d/'game-attempt.launched').read_text().strip();p=subprocess.run([adb,'-s','ff1a3e43','shell','simpleperf report -i '+remote+'/cpu.perf --sort tid,dso,symbol --percent-limit 0 --raw-period -n --csv'],capture_output=True);assert p.returncode==0;(d/'self-report.csv').write_bytes(p.stdout)
 mains=[int(t)for t,x in row['threads'].items()if x['role']=='main'];assert len(mains)==1;tid=mains[0];total=0;local={};periods={}
 for line in (d/'self-report.csv').read_text().splitlines():
  c=next(csv.reader([line]))
  if len(c)<5:continue
  try:period,n,t=int(c[0].strip()),int(c[1].strip()),int(c[2].strip())
  except ValueError:continue
  if t!=tid:continue
  total+=n;s=c[4].strip();key=None
  if re.fullmatch(r'L_fn_0x1c49380_loc_0x[0-9a-f]+',s)or s in ['_fn_0x1c49380_original','_fn_0x1c49380']:key='original_1c49380_and_gate'
  if re.fullmatch(r'L_fn_0x771910_loc_0x[0-9a-f]+',s)or s in ['_fn_0x771910_original','_fn_0x771910']:key='original_771910_and_gate'
  if s in ['t2548_core','c_771910']:key=s
  if key:local[key]=local.get(key,0)+n;periods[key]=periods.get(key,0)+period
 assert total>0
 result.append(dict(run=i,mode=mode,main_tid=tid,total_main_samples=total,local_samples=local,local_period_ns=periods,local_self_percent={k:100*n/total for k,n in local.items()},perf_stderr=(d/'perf.stderr').read_text()))
(R/'local-profile.json').write_text(json.dumps(dict(runs=result,limits=['Self cpu-clock samples; no inclusive call costs or exact local timers','Original-labelled samples include selector gate; C adapter overhead is separate and not attributed to body','Statistical sampling, frequency variation and low local counts limit local-effect claims','Whole main-thread CPU/frame is separately measured by proc stats in windows.json']),indent=2))
print('LOCAL_PROFILE_PASS',len(result))
