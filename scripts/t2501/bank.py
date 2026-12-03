"""Bind T2486 FIFO/CP fixture to the production ABI2 capture controller."""
from pathlib import Path
import subprocess,sys,json,struct,hashlib,time
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2501-trace/bank')/str(time.time_ns());O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t2501/bank');B.mkdir(parents=True,exist_ok=True)
# Generate the existing real-method fixture without rerunning its sanitizer matrix.
g=(W/'scripts/t2486/candidate_bank.py').read_text();g=g[:g.rindex('rows=[]')]
sys.argv=[str(W/'scripts/t2486/candidate_bank.py'),str(W),str(O)]
exec(compile(g,'candidate_bank.py','exec'),{})
s=(O/'candidate-bank.cpp').read_text()
b=(W/'renderer/base133/layers/01/backend.cpp').read_text()
def block(text,start):
 i=text.index(start);j=text.index('{',i);n=1;k=j+1
 while n:n+=(text[k]=='{')-(text[k]=='}');k+=1
 return text[i:k]
s=s.replace('int main(){T2217::Arm();','int main(int argc,char** argv){assert(argc==2);root=argv[1];lift_trace_capture_step(1000000000);assert(!T2217::Armed());lift_trace_capture_action();lift_trace_capture_step(1000000000);assert(T2217::Armed());')
a=s.index(' T2217::Stop();T2217::Event event{};');s=s[:a]+r'''
 lift_trace_capture_step(61000000000ull);
 for(unsigned i=0;i<2200;++i)lift_trace_capture_step(61000000000ull+i*1000000ull);
 char line[160];lift_trace_capture_line(line,sizeof line);puts(line);
 assert(T2217::Sealed() && !T2217::Armed());
 auto n=T2217::Attempts();T2217::Emit(T2217::CpEnter);assert(T2217::Attempts()==n);
 assert(T2217::Lost()==0 && probes==0);
}'''
abi='\n'.join(block(b,x) for x in ['extern "C" uint64_t t2217_trace_status(', 'extern "C" int t2217_trace_read(', 'extern "C" int t2217_trace_arm(', 'extern "C" void t2217_trace_stop('])
stubs=r'''
#include "lift_trace_capture.h"
static const char* root;
extern "C" const char* lift_session_build(){return "T2501-bank";}
extern "C" const char* lift_session_run(){return "fifo-cp";}
extern "C" int lift_session_path(char* out,size_t n,const char* name){int k=snprintf(out,n,"%s/%s",root,name);return k>0 && size_t(k)<n;}
extern "C" void lift_session_log_line(const char* x){puts(x);}
extern "C" int lift_session_failure(const char*,const char*,int64_t,uint64_t,int32_t,uint32_t){return 1;}
extern "C" void lift_threads_trace_snapshot(){}
extern "C" void lift_threads_trace_snapshot_final(){}
'''
s=stubs+abi+'\n'+s
# ABI requires the trace header before exported definitions.
s='#include "t2217_trace.h"\n#include <cassert>\n#include <cstdio>\n'+s
src=B/'bank.cpp';src.write_text(s);(O/'bank.cpp').write_text(s)
flags=['-O1','-g','-fsanitize=address,undefined','-DLIFT_RUNTIME_TRACE=1','-DLIFT_RENDERER_CAPTURE_ONLY=1','-I'+str(W/'runtime/switch/source')]
cmd=['clang-19',*flags,'-c',str(W/'runtime/switch/source/lift_trace_capture.c'),'-o',str(B/'core.o')];subprocess.run(cmd,check=True)
cmd=['clang++-19','-std=c++23','-pthread','-DT2217_TRACE=1',*flags,'-I'+str(W/'renderer/base133/layers/01'),str(src),str(B/'core.o'),'-o',str(B/'bank')];subprocess.run(cmd,check=True)
p=subprocess.run([str(B/'bank'),str(O)],capture_output=True,text=True,timeout=60);(O/'run.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
d=json.loads((O/'trace-abi2.json').read_text());raw=(O/'trace-abi2.bin').read_bytes();events=[dict(zip('serial ns tid kind batch frame object value'.split(),v)) for v in struct.iter_unpack('<8Q',raw)]
assert d['persistence_verified'] and d['lost']==0 and len(events)==d['persisted_records'] and d['status'][7]==d['status'][8]
for k in [1,2,3,7,8,9,10,11,12,13,18,19,20,21,23,24]:assert any(e['kind']==k for e in events),k
published={e['batch']:e['value'] for e in events if e['kind']==3};cp=[e for e in events if e['kind']==7];partial={e['batch'] for e in events if e['kind']==22};assert all(e['batch'] in published or e['batch'] in partial for e in cp)
end2=next(e for e in events if e['batch']==2 and e['kind']==2);start1=next(e for e in events if e['batch']==1 and e['kind']==7);complete1=next(e for e in events if e['batch']==1 and e['kind']==9);assert start1['ns']<end2['ns']<complete1['ns'] and start1['tid']!=end2['tid']
tids={e['tid'] for e in events};assert 0 not in tids and len(tids)>=3
frames={e['frame'] for e in events if e['kind']==18};assert all(any(e['frame']==f and e['kind']==20 for e in events) for f in frames)
r=dict(status='PASS_CANDIDATE_ACTIVATION_EXPORT_READBACK',events=len(events),tids=sorted(tids),batches=published,kinds=sorted({e['kind'] for e in events}),lost=d['lost'],binary_sha256=hashlib.sha256(raw).hexdigest(),limits=['Real FIFO/submit/present wait prefix and CP methods; controlled PM4; Vulkan tail excluded.','Real capture controller and pull ABI; session-path and thread inventory stubs; no Switch SD test.','Synthetic controller clock reaches 60s; host CPU timing is not physical Switch overhead.'])
(O/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
