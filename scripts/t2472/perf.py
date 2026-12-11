from pathlib import Path
import subprocess,json,statistics
O=Path('/mnt/v/masseffect/me1-sw2/out/t2472/bank');B=Path('/tmp/me1-build/t2472-semaphore-bank');B.mkdir(parents=True,exist_ok=True)
for mode in ['baseline','candidate']:
 cmd=['gcc','-std=c11','-O2','-g','-pthread']+(['-DPER_OBJECT'] if mode=='candidate' else [])+[str(O/'bank.c'),'-o',str(B/(mode+'-perf'))]
 subprocess.run(cmd,check=True)
rows=[]
for i in range(7):
 for mode in (['baseline','candidate'] if i%2==0 else ['candidate','baseline']):
  p=subprocess.run(['timeout','30s',str(B/(mode+'-perf')),'--perf'],capture_output=True,text=True);assert p.returncode==0,(mode,p.stderr)
  rows.append(dict(mode=mode,iteration=i,**json.loads(p.stdout)))
summary={m:{k:statistics.median(x[k] for x in rows if x['mode']==m) for k in ['cpu_ns','wall_ns','wait_returns','eligible_sleepers']} for m in ['baseline','candidate']}
result=dict(rows=rows,median=summary,cpu_delta_percent=100*(summary['candidate']['cpu_ns']/summary['baseline']['cpu_ns']-1),scope='Host pthread provider, 8 independent IDs, 4000 round-robin grants; 7 alternating pairs. Process CPU includes workers and main. No console or libnx speedup claim.')
(O/'performance.json').write_text(json.dumps(result,indent=2));print(json.dumps(summary),result['cpu_delta_percent'])
