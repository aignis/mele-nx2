"""Real runtime/backend FIFO + upstream PM4 WAIT_REG_MEM predicate and packets.

Only Vulkan output and generic CP dispatch remain controlled. Never invoke a flip
completion manually, and never bypass a WAIT on timeout: timeout aborts the bank.
"""
from pathlib import Path
import hashlib,json,subprocess,os,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2')
O=R/'out/t2608/tests';B=Path('/tmp/me1-build/t2608-tests')
O.mkdir(parents=True,exist_ok=True);B.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=[]
def run(name,cmd,negative=False):
 if '--resume-arm' in sys.argv and not name.startswith('arm-'):
  log=O/(name+'.log');assert log.is_file(),name
  if negative:assert 'FAIL WAIT_REG_MEM label retained by future flip' in log.read_text()
  elif name=='asan-wait-bank':assert 'PASS real WAIT_REG_MEM:' in log.read_text()
  if '-o' in cmd:assert Path(cmd[cmd.index('-o')+1]).is_file()
  rows.append(dict(name=name,command=list(map(str,cmd)),reused_successful_execution=True,expected_failure=negative,log_sha256=sha(log)))
  print('REUSE',name,flush=True);return
 p=subprocess.run(list(map(str,cmd)),cwd=W,capture_output=True,text=True,timeout=120)
 (O/(name+'.log')).write_text(p.stdout+p.stderr)
 if negative:assert p.returncode!=0 and 'FAIL WAIT_REG_MEM label retained by future flip' in p.stderr
 else:assert p.returncode==0,(name,(p.stdout+p.stderr)[-4000:])
 rows.append(dict(name=name,command=list(map(str,cmd)),returncode=p.returncode,expected_failure=negative))
 print('PASS',name,flush=True)
# Existing directed runtime tests exercise generations, cancellation and locks.
cs=['runtime/switch/test/test_async_flip.c','runtime/switch/source/lift_videoout.c','runtime/switch/source/lift_render_job.c','runtime/switch/source/lift_videocore_bridge.c']
flags=['-std=c11','-D_POSIX_C_SOURCE=200809L','-O1','-g','-pthread','-DLIFT_VIDEOOUT_TEST','-DLIFT_VIDEOCORE','-Iruntime/bare','-Iruntime/switch/source']
run('runtime-asan-compile',['gcc',*flags,'-fsanitize=address,undefined',*cs,'-o',B/'runtime-asan'])
run('runtime-asan',[B/'runtime-asan'])
run('runtime-locks-compile',['gcc',*flags,'-D_GNU_SOURCE','-DLIFT_SYNC_CHECKS',*cs,'runtime/switch/source/lift_sync.c','-o',B/'runtime-locks'])
run('runtime-locks',[B/'runtime-locks'])
run('legacy-videoout-compile',['gcc',*[x for x in flags if x!='-DLIFT_VIDEOCORE'],'runtime/switch/test/test_videoout.c','runtime/switch/source/lift_videoout.c','-o',B/'legacy-videoout'])
run('legacy-videoout',[B/'legacy-videoout'])
tree=Path('/home/icasula/e2-t72-all-in-one/out/t72/library/tree')
pm4=tree/'video_core/amdgpu/pm4_cmds.h';source=pm4.read_text();i=source.index('struct PM4CmdWaitRegMem');end=source.index('\n};',i)+3
wait=source[i:end]
(B/'bit_field.h').write_bytes((tree/'common/bit_field.h').read_bytes())
prefix='''#include <cstdlib>
#include <chrono>
using namespace std::chrono_literals;
#include <cstdint>
#include <span>
#include "bit_field.h"
extern "C" {extern uint8_t* guest;}
namespace T8 {template<class T> T GuestCast(uintptr_t a){return reinterpret_cast<T>(guest+a);}}
using u32=uint32_t;
using PM4Type3Header=uint32_t; // unused header word, exact 4-byte packet layout
#define UNREACHABLE() std::abort()
'''+wait+'''
static_assert(sizeof(PM4CmdWaitRegMem)==28);
#include <atomic>
std::atomic<unsigned> events{},wait_checks{},wait_polls{},wait_requires_event{};
'''
cpp=(R/'out/t2595/tests/backend-bank.cpp').read_text().split('struct Result {')[0]
assert (R/'out/t2595/tests/result.json').is_file()
cpp=prefix+cpp
needle='   }else if(op==0x37){'
assert needle in cpp
cpp=cpp.replace(needle,'''   }else if(op==0x3c){
    const auto* wait_reg_mem=reinterpret_cast<const PM4CmdWaitRegMem*>(words.data()+i);
    assert(events.load()>=wait_requires_event.load());++wait_checks;
    auto end=std::chrono::steady_clock::now()+2s;
    // Exact production memory predicate from PM4CmdWaitRegMem::Test. No skip.
    while(!wait_reg_mem->Test({})){
     ++wait_polls;
     if(std::chrono::steady_clock::now()>end){
      std::fprintf(stderr,"FAIL WAIT_REG_MEM label retained by future flip\\n");std::abort();
     }
     std::this_thread::yield();
    }
'''+needle)
cpp=cpp.replace('*reinterpret_cast<u32*>(address)=words[i+4];','__atomic_store_n(reinterpret_cast<u32*>(guest+address),words[i+4],__ATOMIC_RELEASE);')
cpp+=r'''
extern "C" {
uint8_t* guest=nullptr;
uint64_t lift_videoout_test_tsc(void){return 123;}
uint64_t hle_dispatch(const char*,const uint64_t*){return 0x100000;}
int me1_gnm_dispatch(const char*,const uint64_t*,uint64_t* r){*r=0;return 1;}
void me1_yield(void){std::this_thread::yield();}
int lift_videoout_dispatch(const char*,const uint64_t*,uint64_t*);
int lift_vc_bridge_start(void*,uint32_t,uint32_t,void*,size_t);
void lift_vc_bridge_attach(const uint8_t*,uint64_t);
void lift_vc_bridge_stop(void);
int lift_vc_init(void*,uint32_t,uint32_t,void*,size_t){return 0;}
int lift_vc_register_buffers(uint32_t,uint32_t,const uint64_t*,const LiftVcBufferAttr*){return 0;}
void lift_vc_shutdown(void){context.reset();}
void lift_equeue_trigger_flip(int32_t h,uint64_t arg){assert(h==1);assert(arg==11+events.load()*11);++events;}
}
static uint64_t call(const char* n,uint64_t di=0,uint64_t si=0,uint64_t dx=0,uint64_t cx=0,uint64_t r8=0){
 uint64_t a[38]{},r=0;a[5]=di;a[4]=si;a[3]=dx;a[2]=cx;a[10]=r8;
 assert(lift_videoout_dispatch(n,a,&r));return r;
}
static void put32(unsigned p,uint32_t v){memcpy(guest+p,&v,4);}
static void put64(unsigned p,uint64_t v){memcpy(guest+p,&v,8);}
int main(){
 guest=static_cast<uint8_t*>(calloc(1,64u<<20));assert(guest);reset();
 assert(!lift_vc_bridge_start((void*)1,1920,1080,guest,64u<<20));lift_vc_bridge_attach(guest,64u<<20);
 assert(call("sceVideoOutOpen")==1);put32(0x100c,1920);put32(0x1010,1080);put32(0x1014,1920);put64(0x2000,0x400000);
 assert(!call("sceVideoOutRegisterBuffers",1,0,0x2000,1,0x1000));
 assert(call("sceVideoOutGetBufferLabelAddress",1,0x3000)==16);uint64_t label;memcpy(&label,guest+0x3000,8);
 // Use the runtime's real sceGnmInsertWaitFlipDone encoder, not hand-coded waits.
 assert(!call("sceGnmInsertWaitFlipDone",0x600000,7,1,0));
 std::vector<u32> wait_packet(7);memcpy(wait_packet.data(),guest+0x600000,28);
 assert(wait_packet[0]==0xc0053c00 && wait_packet[1]==0x13);
 auto write=std::vector<u32>{0xc0033700,0x500,u32(label),u32(label>>32),1};
 auto a=write;a.insert(a.end(),{0xc0001000,11});
 auto b=wait_packet;b.insert(b.end(),write.begin(),write.end());b.insert(b.end(),{0xc0001000,22});
 assert(!send(a));until([]{return probes.load()>0;});
 assert(!call("sceVideoOutSubmitFlip",1,0,0,11));
 assert(!send(b));assert(!call("sceVideoOutSubmitFlip",1,0,0,22));
 assert(events==0);wait_requires_event=1;gate=true;drain();
 assert(events==2 && wait_checks==1 && context->gpu->IsSubmitComplete(2));
 assert((consumed==std::vector<u32>{11,22}));
 assert(__atomic_load_n(reinterpret_cast<u64*>(guest+label),__ATOMIC_ACQUIRE)==0);
 // If B is admitted after A has already completed, admission must not re-arm
 // a label before that same batch's WAIT. No manual callbacks in either case.
 wait_requires_event=2;assert(!send(b));assert(!call("sceVideoOutSubmitFlip",1,0,0,33));drain();
 assert(events==3 && wait_checks==2 && context->gpu->IsSubmitComplete(3));
 assert(__atomic_load_n(reinterpret_cast<u64*>(guest+label),__ATOMIC_ACQUIRE)==0);
 printf("PASS real WAIT_REG_MEM: 3 automatic present completions, 3 tickets, 2 packet predicates; queued same-index A/B and later admission; polls=%u\n",wait_polls.load());
 lift_vc_bridge_stop();assert(!call("sceVideoOutClose",1));free(guest);
}
'''
(B/'wait-bank.cpp').write_text(cpp);(O/'wait-bank.cpp').write_text(cpp)
inc=['-I'+str(B),'-I'+str(W/'renderer/base133/layers/01')]
cross=B/'cross/extracted/usr/aarch64-linux-gnu/include/c++/13'
if not cross.is_dir():
 packages=B/'cross';packages.mkdir(exist_ok=True)
 p=subprocess.run(['apt-get','download','libstdc++-13-dev-arm64-cross'],cwd=packages,capture_output=True,text=True);assert p.returncode==0,p.stderr
 debs=list(packages.glob('libstdc++-13-dev-arm64-cross*.deb'));assert len(debs)==1
 subprocess.run(['dpkg-deb','-x',str(debs[0]),str(packages/'extracted')],check=True)
runtime=cs[1:]
for mode,cc,cxx in [('asan','gcc',['clang++-19','-fsanitize=address,undefined']),('arm','aarch64-linux-gnu-gcc',['clang++-19','--target=aarch64-linux-gnu','-nostdinc++','-isystem',str(cross),'-isystem',str(cross/'aarch64-linux-gnu'),'-isystem','/usr/aarch64-linux-gnu/include'])]:
 objs=[]
 for src in runtime:
  obj=B/(Path(src).stem+'-'+mode+'.o');objs.append(obj)
  run(mode+'-'+Path(src).stem,[cc,*flags,*(['-fsanitize=address,undefined'] if mode=='asan' else []),'-c',src,'-o',obj])
 bank=B/('wait-'+mode+'.o')
 run(mode+'-bank-compile',[*cxx,'-std=c++23','-O1','-g','-pthread',*inc,'-c',B/'wait-bank.cpp','-o',bank])
 binary=B/('wait-'+mode)
 if mode=='asan':link=['clang++-19','-fsanitize=address,undefined','-pthread',bank,*objs,'-o',binary]
 else:link=[cc,'-pthread',bank,*objs,'/usr/aarch64-linux-gnu/lib/libstdc++.so.6','-lm','-o',binary]
 run(mode+'-bank-link',link)
 run(mode+'-wait-bank',[binary] if mode=='asan' else ['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',binary])
 if mode=='asan':
  old=B/'old-videoout.c';old.write_bytes(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','7ef80ab7:runtime/switch/source/lift_videoout.c']))
  oldobj=B/'old-videoout.o';run('negative-old-compile',[cc,*flags,'-fsanitize=address,undefined','-c',old,'-o',oldobj])
  run('negative-old-link',['clang++-19','-fsanitize=address,undefined','-pthread',bank,oldobj,*objs[1:],'-o',B/'old-wait'])
  run('negative-7ef80ab7',[B/'old-wait'],negative=True)
(O/'result.json').write_text(json.dumps(dict(task='T2608',status='PASS_REAL_WAIT_REG_MEM_REGRESSION',commands=rows,videoout_sha256=sha(W/'runtime/switch/source/lift_videoout.c'),backend_fixture_sha256=sha(R/'out/t2595/tests/backend-bank.cpp'),generated_bank_sha256=sha(O/'wait-bank.cpp'),pm4_source=dict(path=str(pm4),sha256=sha(pm4),wait_definition_sha256=hashlib.sha256(wait.encode()).hexdigest()),limits=['Actual PM4 WAIT structure/Test and runtime encoder; CP dispatch/output controlled','No manual flip completions, no timeout skip; timeout aborts','No Vulkan/physical/Horizon-image execution']),indent=2)+'\n')
