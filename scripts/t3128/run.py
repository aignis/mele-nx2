"""Immutable-source AArch64 integration bank for the actual submit/present path.

Reuses T3065's scaffolding; substitutes this commit's actual entry points,
FIFO, capture, CP worker and selected actual PM4 arms. Vulkan output and
diagnostic hooks are controlled; other opcode arms abort, never emulate.
"""
from pathlib import Path
import hashlib
import io
import json
import subprocess
import sys
import tarfile

R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2]
G=['git','--git-dir='+str(R/'.git')];PIN=subprocess.check_output([*G,'rev-parse',sys.argv[1]],text=True).strip()
B=Path('/tmp/me1-build/t3128');B.mkdir(parents=True,exist_ok=True)
O=R/'out/t3128';O.mkdir(exist_ok=True)
sources=[];checks=[]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(path):
    raw=subprocess.check_output([*G,'show',PIN+':'+path]);sources.append(dict(path=path,commit=PIN,sha256=hashlib.sha256(raw).hexdigest()));return raw.decode()
def block(s,start):
    i=s.index(start);j=s.index('{',i);n=1;k=j+1
    while n:n+=(s[k]=='{')-(s[k]=='}');k+=1
    return s[i:k]
archive=subprocess.check_output([*G,'archive',PIN,'runtime/switch/source','runtime/bare','renderer/base133/layers/01'])
with tarfile.open(fileobj=io.BytesIO(archive)) as f:f.extractall(B,filter='data')
backend=blob('renderer/base133/layers/01/backend.cpp')
cp=blob('renderer/base133/layers/09/liverpool.cpp')
scaffold=R/'out/t3065/bank.cpp'
assert sha(scaffold)=='ecd9b3444f3c70d56a761e8338759ad884b06b782cd245738f65613ffd6619b4'
s=scaffold.read_text().split('extern "C" {\n#include "lift_videocore_bridge.h"')[0]
s=s.replace('/tmp/me1-build/t3065/',str(B)+'/')
s='#include <unistd.h>\n#include <sys/syscall.h>\n#include "t2736_hooks.h"\n#include "t3059_present.h"\n'+s
s=s.replace('struct Probe {Probe(){++probes;}', 'static uint64_t tid(){return syscall(SYS_gettid);}\nstruct Probe {Probe(){std::printf("TRACE tid=%llu role=CP gated-before-consumption\\n",(unsigned long long)tid());++probes;}')
s=s.replace('namespace AmdGpu {','''namespace T3018 {inline void Enter(uint64_t,uint64_t){}inline void Leave(){}struct Packet{Packet(unsigned,uint32_t){}};}
static uint64_t r0p_ticket(uint64_t){return 0;}static void r0p_bind(uint64_t,uint64_t){}
namespace AmdGpu {''',1)
# The scaffolding owns Vulkan objects only. All synchronization entry bodies below
# are byte-equal to production blobs, including the present function itself.
for key in ['void Liverpool::Process(std::stop_token','u64 Liverpool::SubmitOwnedGfx(']:
    s=s.replace(block(s,key),block(cp,key));checks.append(key)
for key in ['class ApiFifo {','struct CapturedSubmit {','extern "C" int lift_vc_submit_gfx_capture(','extern "C" int lift_vc_present_flip(']:
    s=s.replace(block(s,key),block(backend,key));checks.append(key)
s=s.replace('void wait_pending(){pending.Wait(*gpu);}', 'void wait_pending(){pending.Wait(*gpu);}\n void wait_pending(T3059::Frame& f){f.stage=2;pending.Wait(*gpu,[&](auto& g,uint64_t t){return f.WaitTicket(t,[&]{return g.WaitSubmitTicket(t);});});}')
s=s.replace('bool faulted=false,cache_boundary=false;', 'bool faulted=false,cache_boundary=false;bool frame_has_submit=false,inline_frame=true;')
# Output hook is the only substituted operation inside production present.
pos=s.index('extern "C" int lift_vc_present_flip(')
s=s[:pos]+'''std::atomic<bool> hold_output{},output_entered{};
static void output_buffer(Context&,uint32_t,const char*,bool){
 auto n=++presented;std::printf("TRACE tid=%llu role=vc-api output=%u\\n",(unsigned long long)tid(),unsigned(n));
 output_entered=true;while(hold_output)std::this_thread::yield();
 if(n==2)while(!allow_second)std::this_thread::yield();
 if(fail_present)throw std::runtime_error("controlled output failure");
}
'''+s[pos:]
# Replace the old selected packet loop with this commit's packet loop, retaining
# only the three selected opcode arms and excluding the unused CE path.
graphics=block(cp,'Liverpool::Task Liverpool::ProcessGraphics(')
a=graphics.index('    cblock.Reset();');z=graphics.index('    const bool host_markers_enabled',a)
graphics=graphics[:a]+'    Probe probe;while(!gate)std::this_thread::yield();\n    Task ce_task{};assert(ccb.empty());\n'+graphics[z:]
graphics=graphics.replace('EmulatorSettings.IsVkHostMarkersEnabled()','true').replace('EmulatorSettings.IsVkGuestMarkersEnabled()','true')
a=graphics.index('            case PM4ItOpcode::Nop:');z=graphics.rindex('            dcb = NextPacket')
cases='\n'.join(block(graphics[a:],'case PM4ItOpcode::'+op+':') for op in ['Nop','ContextControl','AcquireMem'])
graphics=graphics[:a]+cases+'\n default: assert(false);\n            }\n'+graphics[z:]
graphics=graphics[:-1]+'    co_return;\n}'
s=s.replace(block(s,'Liverpool::Task Liverpool::ProcessGraphics('),graphics)
s+=blob('scripts/t3128/driver.inc')
for key in checks:
    source=cp if key.startswith(('void Liverpool','u64 Liverpool')) else backend
    assert block(s,key)==block(source,key),key
(B/'bank.cpp').write_text(s);(O/'bank.cpp').write_text(s)
commands=[]
def run(name,cmd,timeout=120):
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout);(O/(name+'.log')).write_text(p.stdout+p.stderr)
    commands.append(dict(name=name,command=cmd,rc=p.returncode));print(name,p.returncode,flush=True)
    assert p.returncode==0,(name,p.stderr[-5000:],p.stdout[-2000:])
flags=['-O1','-g','-pthread','-DLIFT_VIDEOCORE','-DLIFT_VIDEOOUT_TEST','-DT8B_SUBMIT_TEST','-D_POSIX_C_SOURCE=200809L','-I'+str(B/'runtime/switch/source'),'-I'+str(B/'runtime/bare'),'-I'+str(B/'renderer/base133/layers/01'),'-I'+str(B)]
# Scaffolding's exact bit-field header is retained from the audited T3065 bank.
(B/'bit_field.h').write_text(blob('renderer/base133/base/common/bit_field.h'))
objects=[]
for name in ['lift_videoout','lift_render_job','lift_videocore_bridge']:
    obj=B/(name+'.o');run(name,['aarch64-linux-gnu-gcc','-std=c11',*flags,'-c',str(B/'runtime/switch/source'/(name+'.c')),'-o',str(obj)]);objects.append(str(obj))
toolchain=Path('/home/icasula/e3-t235-arm-toolchain/root/usr')
cxx=toolchain/'aarch64-linux-gnu/include/c++/13'
includes=[arg for p in [cxx,cxx/'aarch64-linux-gnu',cxx/'backward'] for arg in ['-isystem',str(p)]]
run('compile',['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-nostdinc++',*includes,*flags,'-c',str(B/'bank.cpp'),'-o',str(B/'bank.o')])
run('link',['aarch64-linux-gnu-gcc','-pthread',str(B/'bank.o'),*objects,str(toolchain/'lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a'),'-lm','-o',str(O/'bank')])
run('qemu',['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(O/'bank')])
# Reuse the pre-existing runtime regression: out-of-order/duplicate completion,
# failure, close/reopen generations and retained slot obligations.
(B/'test_async_flip.c').write_text(blob('scripts/t3128/test_async_flip.c'))
runtime=[str(B/'runtime/switch/source'/(n+'.c')) for n in ['lift_videoout','lift_render_job','lift_videocore_bridge']]
run('runtime-regression-build',['gcc','-std=c11','-fsanitize=address,undefined',*flags,str(B/'test_async_flip.c'),*runtime,'-o',str(B/'runtime-regression')])
run('runtime-regression',[str(B/'runtime-regression')])
for path in ['runtime/switch/source/'+n+'.c' for n in ['lift_videoout','lift_render_job','lift_videocore_bridge']]+['renderer/base133/layers/01/'+n for n in ['t2004_owned_submit.h','t2538_indirect_owner.h','t2567_submit_measure.h','t2595_flip_completion.h','t2600_flip_measure.h','t3065_submit_class.h','t3059_present.h','lift_videocore_abi.h']]:
    expected=hashlib.sha256(blob(path).encode()).hexdigest();assert expected==sha(B/path),path
(O/'receipt.json').write_text(json.dumps(dict(task='T3128',commit=PIN,status='PASS_SELECTED_REAL_PATH_QEMU',sources=sources,commands=commands,exact_bodies=checks,scaffold_sha256=sha(scaffold),binary_sha256=sha(O/'bank'),generated_sha256=sha(O/'bank.cpp'),limits=['Selected inline marker batch; Vulkan output controlled, other PM4 arms abort. Diagnostic T3018 hooks stubbed; synchronization bodies unchanged. No Switch runtime or performance claim.']),indent=2)+'\n')
