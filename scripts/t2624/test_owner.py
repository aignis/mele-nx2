"""Exercise inserted ticket probes in real CP methods, not a provider model."""
from pathlib import Path
import subprocess,sys,json,io,tarfile,re
R=Path('/mnt/v/masseffect/me1-sw2');O=Path(sys.argv[1]);C=sys.argv[2];H=Path(sys.argv[3]);O.mkdir(parents=True,exist_ok=False);S=O/'source';S.mkdir()
data=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'archive',C,'runtime','renderer/base133/layers/09/liverpool.cpp','renderer/base133/base/video_core/amdgpu/liverpool.h','scripts/t2004/worker_bank.py'])
with tarfile.open(fileobj=io.BytesIO(data))as t:t.extractall(S,filter='data')
script=(S/'scripts/t2004/worker_bank.py').read_text().replace("pathlib.Path('/tmp/me1-build/t2004/worker')",'pathlib.Path('+repr(str(O/'worker'))+')')
script=re.sub(r'\bfinished\b','worker_finished',script)
script=script.replace("cpp=r'''", "cpp='#include \\\""+str(S/'runtime/switch/source/t2624_trace.cpp')+"\\\"\\n'+r'''",1)
script=script.replace("'clang++-19',","'clang++-19','-DLIFT_FLIP_DIAGNOSTIC=1','-DLIFT_RUNTIME_TRACE=0',")
script=script.replace('int main(){using AmdGpu::Liverpool;','int main(){assert(t2624_trace_arm());auto root=lift_flip_probe_begin(LIFT_FLIP_SUBMIT_BEGIN,1,77);using AmdGpu::Liverpool;')
needle='assert(probes==0);puts('
checks='''assert(probes==0);lift_flip_probe_end(LIFT_FLIP_SUBMIT_END,root,1,0);t2624_trace_stop();
 uint64_t status[11];assert(t2624_trace_status(status,11)==11 && status[10] && !status[9]);
 unsigned complete=0,issued=0;T2624Event event;
 for(uint64_t cursor=0;t2624_trace_read(cursor,&event);++cursor){
  if(event.kind==LIFT_FLIP_COMPLETED){assert(event.frame==1 && event.ticket && event.tid!=T2217::Tid());complete++;}
  if(event.kind==LIFT_FLIP_TICKETS){assert(event.frame==1);issued++;}
 }
 assert(complete==2 && issued==2);puts("PASS owner probes actual protected requested/completed + explicit CP frame mapping");puts('''
assert needle in script;script=script.replace(needle,checks,1)
f=O/'worker_bank.py';f.write_text(script)
def run(name,cmd):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=120);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,(p.stdout+p.stderr)[-3000:]);print(name,'PASS',flush=True)
run('native-owner',['python3',f,S,O])
exe=O/'owner-arm'
run('build-arm-owner',['clang++-19','--target=aarch64-linux-gnu','-nostdlib++','-nostdinc++','-isystem',H,'-isystem',H/'aarch64-linux-gnu','-isystem','/usr/aarch64-linux-gnu/include','-std=c++23','-O1','-pthread','-DLIFT_FLIP_DIAGNOSTIC=1','-DLIFT_RUNTIME_TRACE=0',O/'worker/worker.cpp','/usr/aarch64-linux-gnu/lib/libstdc++.so.6','-lm','-o',exe])
run('arm-owner',['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',exe])
P=S/'runtime/switch/source'
for name in ['t2624_trace.cpp','lift_trace_capture.c','lift_trace_capture_switch.c','lift_overlay.c']:
 cpp=name.endswith('.cpp');cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'+('g++'if cpp else 'gcc')
 run('switch-'+name,[cc,'-std='+('c++23'if cpp else 'gnu11'),'-O2','-D__SWITCH__','-DLIFT_FLIP_DIAGNOSTIC=1','-DLIFT_RUNTIME_TRACE=0','-I/opt/devkitpro/libnx/include','-I'+str(P),'-I'+str(S/'runtime/bare'),'-c',P/name,'-o',O/(name+'.switch.o')])
(O/'owner-tests.json').write_text(json.dumps(dict(commit=C,status='PASS_ON_ACTUAL_CP_OWNER_METHODS_AND_SWITCH_SMOKE',limits=['Controlled generic PM4 body, real worker/publication/coroutine/ticket methods.','Switch compile smoke, no physical run or full video_core archive.']),indent=2))
