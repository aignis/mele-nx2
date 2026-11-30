from pathlib import Path
import tempfile,json,struct,importlib.util
spec=importlib.util.spec_from_file_location('trace_analysis',Path(__file__).with_name('analyze.py'));a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
root=Path(__file__).resolve().parents[3]/'out/t1198/time-analysis-test';root.mkdir(parents=True,exist_ok=True);a.W=root
run=root/'synthetic';d=run/'device';d.mkdir(parents=True,exist_ok=True)
(run/'execution.json').write_text(json.dumps({'mode':'on'}));(d/'startup.log').write_text('T976_BOUNDARY tid=1 flip=30 cpu_ns=500000000 wall_ns=1000000000\nT976_BOUNDARY tid=1 flip=150 cpu_ns=15500000000 wall_ns=31000000000\nT899_CAPTURE_SEALED\n')
events=[]
def event(t,k,obj=0,value=0,sp=0,f0=0,f1=0):
 e=[0]*16;e[0]=e[2]=int(t*1e9);e[1]=e[3]=int(t*.5e9);e[4]=k;e[5]=obj;e[6]=value;e[7]=2**64-1;e[8]=f0;e[9]=f1;e[13]=sp;events.append(e)
for time in [0.5,1,31,40,42,60,61,62]:
 if time==40:event(time,1,obj=256,sp=100)
 if time==42:event(time,2,obj=256,value=1,sp=100,f0=5,f1=1);event(time,3,obj=256,sp=100)
 if time==60:event(time,1,obj=512,sp=200)
 for cat in range(6):event(time,20,obj=cat,value=int(time*.5e9) if cat in [0,3] else 0,f0=int(time*.5e9) if cat==0 else 0)
h=[0]*16;h[:6]=[0x3131393854494d45,3,2097152,1,2**64-1,len(events)]
for i,e in enumerate(events):e[15]=i+1
(d/'time-1.bin').write_bytes(a.S.pack(*h)+b''.join(a.S.pack(*e) for e in events))
r=a.analyze('synthetic');v=r['windows']['after150'];assert v['episodes']['complete']==1 and v['episodes']['right_censored']==1,v['episodes'];assert abs(v['loop_wall_fraction']-.1)<1e-10,v;assert v['episodes']['zero']==5 and v['episodes']['nonzero']==1;assert abs(sum(v['exclusive_wall_ms'].values())-30000)<1e-5;assert abs(v['cpu_ms']-15000)<1e-5
# A torn publication must be reported, not silently interpreted as an event.
events[-1][15]=0;(d/'time-1.bin').write_bytes(a.S.pack(*h)+b''.join(a.S.pack(*e) for e in events));bad=a.analyze('synthetic');assert bad['losses']['1']['commit_errors']==1
print('ANALYSIS PASS independent wall/CPU budget, complete and censored episodes, full return counts, torn record detection')
