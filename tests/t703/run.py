#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib,sys
r=Path(__file__).resolve().parents[2];out=r/'out/t703/tests';out.mkdir(parents=True,exist_ok=True)
def function(s,key):
 a=s.index(key);b=s.index('{',a);depth=1;c=b+1
 while depth:
  if s[c]=='{':depth+=1
  if s[c]=='}':depth-=1
  c+=1
 return s[a:c]
vc=r/'renderer/switch_videocore';s=(vc/'nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp').read_text()
a=s.index('    // Candidate67:');b=s.index('    { T272::Caller refresh_caller',a);gate=s[a:b]
s=(vc/'diagnostics/t8_oom_diag.cpp').read_text();a=s.index('static bool bink_handles');b=s.index('extern "C" void t537_work',a);handles=s[a:b]
fios=(r/'runtime/bare/libc_shims.c').read_text();a=fios.index('            if (n) {\n                extern void t33_bink_read');b=fios.index('            if (n) fios_patch_coalesced',a);read=fios[a:b]
close=function(fios,'static void fios_hclose(')
s=(vc/'nro32/src/video_core/renderer_vulkan/vk_master_semaphore.cpp').read_text();wait=function(s,'void MasterSemaphore::Wait(')+'\n'+function(s,'vk::Result MasterSemaphore::Wait(')
prefix=r"""
#include "t63_submit_gate.h"
#include "t8_diag_switches.h"
#include "t662_eos.h"
#include <cassert>
#include <cstring>
#include <cstdio>
#include <stdexcept>
#include <limits>
using u64=uint64_t;
std::mutex t33_mutex;
extern "C" void t33_bink_read(const char*){} // sticky name has no activity effect
struct FH {int used;int64_t shfd;char tail[48];} fios_handles[64]{};
int fios_handle_ok(int h){return h>0&&h<64&&fios_handles[h].used;}
int sh_close(int64_t){return 0;}
"""
text=prefix+handles+close+'\nvoid Read(unsigned h,unsigned n){'+read+'}\n'
text+=r"""
namespace vk {enum class Result:int32_t {eSuccess=0,eTimeout=2,eErrorDeviceLost=-4,eUnknown=-1};
struct SemaphoreWaitInfo{unsigned semaphoreCount;int* pSemaphores;u64* pValues;};}
namespace T514 {template<class D> void DeviceLost(D,int,const char*){}}
#define ASSERT_MSG(ok,...) do{if(!(ok))throw std::runtime_error("device lost");}while(0)
constexpr u64 WAIT_TIMEOUT=std::numeric_limits<u64>::max();
struct MasterSemaphore {
 int result=0,then=0,calls=0;bool free=false;u64 last=0,limit=0;
 struct Sem {int value;int& get(){return value;}} semaphore;
 struct Device {MasterSemaphore* m;vk::Result waitSemaphores(const vk::SemaphoreWaitInfo* i,u64 timeout){m->last=*i->pValues;m->limit=timeout;++m->calls;int r=m->result;m->result=m->then;return vk::Result(r);}};
 struct Instance {MasterSemaphore* m;Device GetDevice(){return {m};}int GetGraphicsQueue(){return 0;}} instance{this};
 bool IsFree(u64){return free;}void Refresh(){}
 void Wait(u64);vk::Result Wait(u64,u64);
};
"""+wait+r"""
namespace T8::Profile {inline int finish,count;void CountFinish(){++count;}struct Scope{Scope(int){}};}
extern "C" void lift_overlay_log(const char*,...){}
#include "t8_overlay_bridge.inc"
extern "C" void t63_gate_format(char*,size_t);
void Submit(MasterSemaphore& master_semaphore,u64 signal_value){
"""+gate+r"""
}
int main(){
 assert(t8_diag_get(T8_DIAG_BINK_FINISH)==0);
 t8_diag_reset();assert(t8_diag_get(T8_DIAG_BINK_FINISH)==T537_BINK_FINISH_DEFAULT);
 assert(T662::mode==T662::Immediate&&t8_diag_get(T8_DIAG_PREALLOC64)==0);
 assert(t8_diag_set(6,0)==-1&&t8_diag_set(T8_DIAG_BINK_FINISH,2)==-1);
 for(int mode=0;mode<2;++mode)for(int active=0;active<2;++active){
  t8_diag_set(T8_DIAG_BINK_FINISH,mode);t537_bink_handle(1,active);MasterSemaphore m;
  auto before=T63::waits.load();Submit(m,10+mode*2+active);
  assert(T63::waits==before+(mode));assert(m.calls==(mode));if(m.calls)assert(m.last==12+active&&m.limit==WAIT_TIMEOUT);
 }
 t537_bink_handle(1,0);t33_bink_read("sticky.bik");assert(!t537_bink_active());
 fios_handles[2].used=1;strcpy(fios_handles[2].tail,"intro.BIK");Read(2,0);assert(!t537_bink_active());
 Read(2,4);Read(2,4);assert(t537_bink_active());auto opened=T63::opens.load();
 fios_handles[3].used=1;strcpy(fios_handles[3].tail,"other.bik");Read(3,4);assert(T63::opens==opened+1);
 fios_hclose(2);fios_hclose(2);assert(t537_bink_active());fios_hclose(3);assert(!t537_bink_active());
 fios_handles[2].used=1;strcpy(fios_handles[2].tail,"reuse.txt");Read(2,4);assert(!t537_bink_active());fios_hclose(2);
 {
  auto idle_submits=T63::submits.load(),idle_waits=T63::waits.load(),idle_attempts=T63::attempts.load();
  t8_diag_set(T8_DIAG_BINK_FINISH,1);
  char label[128];lift_overlay_diagnostic_line(9,label,sizeof label);
  assert(strstr(label,"Espera GPU global On efectivo=1"));
  assert(T63::submits==idle_submits&&T63::waits==idle_waits&&T63::attempts==idle_attempts);
  for(unsigned movie=0;movie<2;++movie) {
   fios_handles[2].used=1;strcpy(fios_handles[2].tail,"GLO_Relay_LOAD.bik");
   Read(2,8);fios_hclose(2);assert(!t537_bink_active());
   for(unsigned i=0;i<12;++i) {
    auto w=T63::waits.load(),a=T63::attempts.load(),ret=T63::returned.load();
    MasterSemaphore m;Submit(m,500+movie*12+i);
    assert(m.calls==1&&m.last==500+movie*12+i&&T63::waits==w+1&&T63::attempts==a+1&&T63::returned==ret+1);
    assert(T63::Latest().waits==1&&T63::Latest().attempts==1);
   }
  }
  t8_diag_set(T8_DIAG_BINK_FINISH,0);auto w=T63::waits.load();
  for(unsigned i=0;i<12;++i){MasterSemaphore m;Submit(m,600+i);assert(!m.calls);}
  assert(T63::waits==w);assert(T63::eligible==T63::submits);
 }
 t537_bink_handle(1024,1);assert(!t537_bink_active());
 t537_bink_handle(2,0);t8_diag_set(T8_DIAG_BINK_FINISH,1);
 ++T63::dcb_begin;++T63::dcb_live;
 MasterSemaphore retry;retry.result=2;auto n=T63::timeout.load();Submit(retry,99);assert(retry.calls==2&&T63::timeout==n+1&&T63::Latest().attempts==2);
 MasterSemaphore cached;cached.free=true;Submit(cached,100);assert(cached.calls==0&&T63::Latest().attempts==1);
 MasterSemaphore lost;lost.result=-4;n=T63::errors;bool caught=false;try{Submit(lost,101);}catch(...){caught=true;}assert(caught&&T63::errors==n+1&&T63::Latest().result==-4);
 MasterSemaphore other;other.result=-1;n=T63::errors;Submit(other,102);assert(T63::errors==n+1&&other.calls==2);
 --T63::dcb_live;++T63::dcb_end;assert(T63::dcb_submits==4&&T63::dcb_waits==4);
 n=T63::attempts;MasterSemaphore bounded;bounded.result=2;assert(bounded.Wait(103,123)==vk::Result::eTimeout&&bounded.limit==123&&T63::attempts==n);
 char line[768];t63_gate_format(line,sizeof line);assert(strstr(line,"effective=1")&&strstr(line,"timeout=1")&&strstr(line,"dcb_wait=4"));puts(line);
 assert(lift_overlay_diagnostic_count()==10);lift_overlay_diagnostic_action(9,1);lift_overlay_diagnostic_line(9,line,sizeof line);assert(strstr(line,"Off")&&strstr(line,"efectivo=0"));
 lift_overlay_diagnostic_action(9,-1);assert(t8_diag_get(T8_DIAG_BINK_FINISH)==1);
 t8_diag_reset();assert(t8_diag_get(T8_DIAG_BINK_FINISH)==T537_BINK_FINISH_DEFAULT&&T662::mode==T662::Immediate);
 t537_bink_handle(2,0);t63_gate_format(line,sizeof line);assert(strstr(line,"scope=global")&&strstr(line,"bink_active=0")&&strstr(line,"effective=0"));
 // bounded wrap, one row per submitted tick, and no waits when inactive.
 t8_diag_set(T8_DIAG_BINK_FINISH,0);n=T63::waits;for(unsigned i=200;i<400;++i){MasterSemaphore m;Submit(m,i);}assert(T63::Latest().tick==399&&T63::waits==n);
 puts("T703 PASS off/on overrides FIOS-read-close-reuse tick wait cached retry timeout lost error ring DCB EOS");
}
"""
(out/'probe.cpp').write_text(text)
flags=['-std=c++20','-O2','-pthread','-ffunction-sections','-fdata-sections','-I'+str(vc/'include'),'-I'+str(vc/'abi'),'-I'+str(r/'runtime/switch/source'),'-I'+str(r/'runtime/include')]
cross=Path('/home/icasula/e1-t670-audio-lock/out/t670/toolchain/usr/bin/aarch64-linux-gnu-g++-13')
report=[]
for arch,cc,extra,run in ([] if '--tail' in sys.argv else [('host','g++',[],[]),('aarch64',str(cross),['-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-B/usr/aarch64-linux-gnu/bin/','-B/usr/aarch64-linux-gnu/lib/','-L'+str(cross.parents[1]/'lib/gcc-cross/aarch64-linux-gnu/13'),'-L/usr/aarch64-linux-gnu/lib','-isystem','/usr/aarch64-linux-gnu/include','-static'],['qemu-aarch64-static'])]):
 for default in [0]:
  exe=out/(arch+str(default));cmd=[cc,*extra,*flags,'-DT537_BINK_FINISH_DEFAULT='+str(default),str(out/'probe.cpp'),str(vc/'diagnostics/t8_diag_switches.cpp'),'-Wl,--gc-sections','-o',str(exe)]
  p=subprocess.run(cmd,capture_output=True,text=True);(out/(exe.name+'-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
  p=subprocess.run([*run,str(exe)],capture_output=True,text=True,timeout=20);(out/(exe.name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
  print(arch,default,p.stdout.strip(),flush=True);report.append(dict(arch=arch,default=default,status='PASS',sha256=hashlib.sha256(exe.read_bytes()).hexdigest()))
if report:(out/'results.json').write_text(json.dumps(report,indent=2)+'\n')

(out/'tracker.cpp').write_text('#include "t63_submit_gate.h"\nstd::mutex t33_mutex;\n'+handles+'\nextern "C" void t33_bink_read(const char*){}\n')
for arch,cc,cxx,extra,run in [('host','gcc','g++',[],[]),('aarch64','aarch64-linux-gnu-gcc',str(cross),['-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-B/usr/aarch64-linux-gnu/bin/','-B/usr/aarch64-linux-gnu/lib/','-L'+str(cross.parents[1]/'lib/gcc-cross/aarch64-linux-gnu/13'),'-L/usr/aarch64-linux-gnu/lib','-isystem','/usr/aarch64-linux-gnu/include','-static'],['qemu-aarch64-static'])]:
 obj=out/(arch+'-fios.o');exe=out/(arch+'-fios')
 cflags=['-DME1_FIOS_TEST','-O2','-pthread','-ffunction-sections','-fdata-sections']
 # Runtime's host-only test shell has no AArch64 implementation; select it for Linux/QEMU.
 fixture=(r/'tests/t63/fios.c').read_text().replace('#include "../../runtime/bare/libc_shims.c"','#include "shim.c"')
 shim=(r/'runtime/bare/libc_shims.c').read_text().replace('#if !defined(__aarch64__) && !defined(ME1_SERVICE_TEST)','#if !defined(ME1_SERVICE_TEST)')
 fixture='\n'.join(line for line in fixture.split('\n') if not line.startswith('int me1_math_dispatch_frame(')); (out/'shim.c').write_text(shim);(out/'fios.c').write_text(fixture)
 cmds=[[cc,*extra,*cflags,'-I'+str(r/'runtime/bare'),'-c',str(out/'fios.c'),'-o',str(obj)],[cxx,*extra,*flags,str(out/'tracker.cpp'),str(obj),'-Wl,--gc-sections','-o',str(exe)]]
 for cmd in cmds:
  p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr[-2000:]
 p=subprocess.run([*run,str(exe)],capture_output=True,text=True,timeout=20);(out/(exe.name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
 print(arch,p.stdout[-150:],flush=True)

subprocess.run(['gcc','-O2',str(r/'tests/t63/overlay.c'),str(r/'runtime/switch/source/lift_overlay.c'),'-o',str(out/'overlay')],check=True)
subprocess.run([str(out/'overlay')],check=True);print('T63 OVERLAY navigation PASS')

for name,source in [('cadence',r/'tests/t63/cadence.c'),('session',r/'runtime/switch/test/test_profile_session.c')]:
 exe=out/name
 subprocess.run(['gcc','-D_GNU_SOURCE','-O2','-pthread','-I'+str(r/'runtime/switch/source'),str(source),str(r/'runtime/switch/source/lift_session.c'),'-o',str(exe)],check=True)
 p=subprocess.run([str(exe)],capture_output=True,text=True,check=True);print(p.stdout.strip());(out/(name+'.log')).write_text(p.stdout+p.stderr)
