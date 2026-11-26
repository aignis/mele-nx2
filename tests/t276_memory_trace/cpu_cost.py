from pathlib import Path
import subprocess,tempfile,statistics,json,re
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;O=R/'out/t276';E=T/'evidence';S=R/'runtime/switch/source';rows=[]
for enabled in [0,1]:
 source=S/'lift_heap_core.c' if enabled else Path('/home/icasula/e2-t272-nro27/runtime/switch/source/lift_heap_core.c');cmd=['gcc','-O2','-I'+str(S),str(T/'cpu_cost.c'),str(source),'-o',str(O/('cpu-cost'+str(enabled)))]
 if enabled:cmd+=['-DTRACE_ON',str(S/'lift_session.c')]
 p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr[-1500:]
 for repeat in range(3):
  root=Path(tempfile.mkdtemp(prefix='cpu-cost-',dir=O));p=subprocess.run([str(O/('cpu-cost'+str(enabled))),str(root)],capture_output=True,text=True);assert p.returncode==0,p.stderr
  row=dict((k,int(v)) for k,v in re.findall(r'(\w+)=(\d+)',p.stdout));row.update(enabled=enabled,repeat=repeat);rows.append(row)
med={str(k):int(statistics.median(x['elapsed_ns'] for x in rows if x['enabled']==k)) for k in [0,1]}
(E/'cpu-cost.json').write_text(json.dumps(dict(scope='128 mixed guest heap malloc/memalign/realloc/copy/free/calloc iterations against exact27 control, three repeats; native WSL ext4, not Switch menu/game. Every iteration checks content and allocator invariants.',median_elapsed_ns=med,ratio=med['1']/med['0'],runs=rows),indent=2));print('CPU_COST',med,'ratio',med['1']/med['0'])
