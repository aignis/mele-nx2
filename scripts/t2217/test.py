from pathlib import Path
import subprocess,sys,json,shutil
R=Path(sys.argv[1]);O=Path('/mnt/v/masseffect/me1-sw2/out/t2217-trace');O.mkdir(exist_ok=True);W=Path('/tmp/me1-build/t2217');W.mkdir(parents=True,exist_ok=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
header=R/'renderer/base133/layers/01';rows=[]
for mode in ['absent','0','1']:
 cmd=['clang++-19','-std=c++23','-O2','-pthread','-I'+str(header),str(R/'scripts/t2217/test_trace.cpp'),'-o',str(W/('test-'+mode))]
 if mode!='absent':cmd+=['-DT2217_TRACE='+mode]
 subprocess.run(cmd,check=True);p=subprocess.run([str(W/('test-'+mode))],text=True,capture_output=True,check=True);(O/('trace-'+mode+'.log')).write_text(p.stdout);rows.append(dict(mode=mode,command=cmd,result=p.stdout.strip()))
 cost=subprocess.run([str(W/('test-'+mode)),'--cost'],text=True,capture_output=True,check=True);(O/('cost-'+mode+'.log')).write_text(cost.stdout)
# Existing production worker/ticket/destruction bank; isolate its temporary paths.
s=(R/'scripts/t2004/worker_bank.py').read_text().replace('/tmp/me1-build/t2004/worker','/tmp/me1-build/t2217/worker')
s=s.replace("cpp=r'''", "cpp='#include \\\""+str(header/'t2217_trace.h')+"\\\"\\n'+r'''",1)
# Pass the real trace header to every generated worker variant via the compiler.
s=s.replace("'clang++-19',", "'clang++-19','-DT2217_TRACE=1',")
# Arm and assert cross-thread queue->CP causal links in the real-method fixture.
s=s.replace('int main(){using AmdGpu::Liverpool;', 'int main(){assert(T2217::Arm());using AmdGpu::Liverpool;')
checks=r'''
 {std::vector<uint64_t> published; unsigned completions=0, cp=0;
 for(uint64_t i=0;i<T2217::Attempts();++i){T2217::Event e;assert(T2217::Read(i,e));
 if(e.kind==T2217::Enqueue || e.kind==T2217::PublishFailed)published.push_back(e.batch);
 if(e.kind==T2217::CpEnter){++cp;assert(e.batch && std::find(published.begin(),published.end(),e.batch)!=published.end());}
 if(e.kind==T2217::CpComplete)++completions;
 }assert(cp>=4 && completions==2 && T2217::Lost()==0);}
'''
s=s.replace('assert(probes==0);puts(',checks+'assert(probes==0);puts(')
s=s.replace('#include <atomic>','#include <algorithm>\n#include <atomic>',1)
f=W/'worker_bank.py';f.write_text(s)
p=subprocess.run(['python3',str(f),str(R),str(O)],text=True,capture_output=True);(O/'worker-bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2500:]
# Existing real backend and runtime bridge bank, unchanged runtime sources.
s=(R/'scripts/t2004/run_bank.py').read_text().replace('/tmp/me1-build/t2004/bank','/tmp/me1-build/t2217/backend')
s=s.replace("flags=['-O1'", "flags=['-DT2217_TRACE=1','-O1'")
f=W/'backend_bank.py';f.write_text(s)
p=subprocess.run(['python3',str(f),str(R),str(O)],text=True,capture_output=True);(O/'backend-bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2500:]
# Target syntax/ABI smoke for the exact Switch TID and atomic implementation.
(W/'target.cpp').write_text('#include "t2217_trace.h"\nvoid probe(){T2217::Emit(T2217::BridgeEnter); }\n')
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++','-std=c++23','-O2','-D__SWITCH__','-DT2217_TRACE=1','-I/opt/devkitpro/libnx/include','-I'+str(header),'-c',str(W/'target.cpp'),'-o',str(W/'target.o')]
p=subprocess.run(cmd,text=True,capture_output=True);(O/'target-smoke.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
(O/'tests.json').write_text(json.dumps(dict(trace=rows,worker_log='worker-bank.log',limits='Linux host wall cost includes thread creation; not Switch overhead; no NRO or complete video_core compilation.'),indent=2)+'\n')
print('PASS trace absent/0/1 and production Liverpool worker bank')
