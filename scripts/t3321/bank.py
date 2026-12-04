"""Selected frame writer lifecycle endpoints; injected SDK registry, not OS lifecycle coverage."""
import json,subprocess,importlib.util,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3321';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3321');B.mkdir(parents=True,exist_ok=True)
f=(W/'scripts/t3299/fixture.cpp').read_text(encoding='utf-8-sig')
a=f.index('extern "C" int lift_threads_frame_one');b=f.index('int main(',a)
f=f[:a]+'''static bool worker=false;static unsigned gen=1;
extern "C" int lift_threads_frame_one(uint32_t h,int32_t s,int32_t r,uint64_t g,LiftFrameThread*p){*p={h,8,g,ticks*2,1000000000,wall,wall,s,r,0,0,2};return 1;}
extern "C" int lift_threads_frame_all(LiftFrameThread*p,size_t){lift_threads_frame_main(p,0);if(!strcmp(mode,"registry-overflow"))return -1;if(!worker)return 1;lift_threads_frame_one(8,0,2,gen,p+1);if(!strcmp(mode,"query-failed"))p[1].rc=55;if(!strcmp(mode,"alias-CP")){p[2]=p[1];p[2].slot=-2;return 3;}return 2;}
''' + '''int main(int argc,char**argv){mode=argv[1];lift_frame_begin(1000);
 for(unsigned i=0;i<4;i++){
  if(i==1){wall+=100;ticks+=10;
   if(!strcmp(mode,"birth-exit")||!strcmp(mode,"start-failed")||!strcmp(mode,"detached")||!strcmp(mode,"no-join")){lift_frame_lifetime_result(0,0,2,1,8,!strcmp(mode,"start-failed")?44:0);wall+=100;ticks+=10;lift_frame_lifetime_result(!strcmp(mode,"birth-exit")?2:1,0,2,1,8,0);}
   if(!strcmp(mode,"lifetime-overflow"))for(int j=0;j<257;j++)lift_frame_lifetime_result(0,j,2,j+1,j+8,0);
  }
  worker=!strcmp(mode,"query-failed")||!strcmp(mode,"alias-CP")||!strcmp(mode,"handle-reuse");if(!strcmp(mode,"handle-reuse")&&i>0)gen=2;
  lift_frame_cut(1000,i);wall+=1000;ticks+=100;
 }
 lift_frame_end();}
'''
(B/'fixture.cpp').write_text(f)
s=(W/'scripts/t3299/bank.py').read_text(encoding='utf-8-sig');s=s[:s.index("s=importlib.util.spec_from_file_location")];s=s.replace("O=R/'out/t3299'","O=R/'out/t3321'").replace("B=Path('/tmp/me1-build/t3299')","B=Path('/tmp/me1-build/t3321')").replace("W/'scripts/t3299/fixture.cpp'","B/'fixture.cpp'")
ns=dict(__file__=str(W/'scripts/t3299/bank.py'));exec(compile(s,'selected-writers','exec'),ns)
(O/'provenance.json').write_text(json.dumps(ns['provenance'],indent=2))
sp=importlib.util.spec_from_file_location('reader',W/'scripts/t3191/read.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);results=[]
for case in ['birth-exit','start-failed','detached','no-join','handle-reuse','alias-CP','query-failed','registry-overflow','lifetime-overflow']:
 d=O/case;d.mkdir(exist_ok=True);trace=d/'frame-cpu-waits.jsonl'
 if trace.exists():trace.rename(d/('previous-'+str(trace.stat().st_mtime_ns)+'.jsonl'))
 p=subprocess.run([str(B/'bank'),case],cwd=d,capture_output=True,text=True);assert p.returncode==0,p.stderr
 try:r=m.read(trace);rejected=None
 except (ValueError,KeyError)as e:r=None;rejected=str(e)
 (d/'reader.json').write_text(json.dumps(dict(report=r,rejected=rejected),indent=2))
 if case=='birth-exit':assert any(t['coverage']=='born_and_exited_between_cuts'and t['valid']for q in r['frames']for t in q.get('thread_cpu',[]))
 elif case=='alias-CP':assert rejected and 'alias' in rejected
 else:assert rejected or not r['complete'],case
 if r:
  for q in r['frames']:
   invalid=[t for t in q.get('thread_cpu',[])if not t['valid']]
   assert all(t['cpu_ns'] is None for t in invalid)
   if invalid:assert q['total_thread_cpu_ns'] is None and q['unknown_threads']
 results.append(dict(case=case,rejected=rejected,complete=r['complete']if r else False,trace=str(trace),sha256=hashlib.sha256(trace.read_bytes()).hexdigest()))
(O/'bank.json').write_text(json.dumps(dict(task='T3321',cases=results,scope='Receipt-selected T3280 frame writer and T3191 reader; SDK registry and lifecycle endpoints injected. No execution of OS start/detach/reap/registry overflow implementations.',gap='T3302 registry/OS lifecycle producers not exercised here; injected registry-unavailable result differs from real capacity overflow. Deliver to E1 for actual registry fixture.',global_pass=False),indent=2));print('PASS nine selected-writer lifecycle/error cases; OS registry coverage remains unaccredited')


