from pathlib import Path
import subprocess,json,hashlib,sys,shutil
O=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-gpu-fixed');B=O.with_name('124-terminal-gpu');s=O/'source';here=Path(__file__).parent
# Compile the literal production provider body with the real budget and formatter.
body=(s/'t196_buffer_diag.cpp').read_text().split('extern "C" size_t lift_terminal_gpu_snapshot',1)[1].split('extern "C" void lift_terminal_gpu_initialized',1)[0]
cpp='''#include "terminal_gpu.h"
#include "t514_budget.h"
#include <cassert>
#include <thread>
#include <chrono>
namespace T198 { struct Sample {uint64_t live{},peak{},returned{},errors{};}; Sample Capture(){return {};}}
namespace T8::Diag { unsigned Get(int){return 0;} }
#define T8_DIAG_GC 0
extern "C" uint64_t lift_terminal_clock_ns(){return 1;}
extern "C" void lift_terminal_record(const char*,const void*,size_t){}
extern "C" size_t lift_terminal_gpu_snapshot'''+body+'''
int main(){
 char out[2048];uint32_t flags=2;assert(T514::Configure(1,&flags));
 // Same caller owns the admission lock: a blocking Capture would deadlock.
 {T514::BudgetLock lock;auto t=std::chrono::steady_clock::now();lift_terminal_gpu_snapshot(out,sizeof out);assert(std::chrono::steady_clock::now()-t<std::chrono::milliseconds(100));assert(strstr(out,"gpu_state=unavailable"));assert(!strstr(out,"total=") && !strstr(out,"driver_live="));}
 std::atomic<bool> held{},done{};
 std::thread owner([&]{T514::BudgetLock lock;held=true;while(!done.load())std::this_thread::yield();});
 while(!held.load())std::this_thread::yield();
 lift_terminal_gpu_snapshot(out,sizeof out);assert(strstr(out,"reason=budget_contended"));done=true;owner.join();
 std::atomic<bool> stop{};std::thread writer([&]{while(!stop){assert(T514::Reserve(123,0));T514::Release(123,0);}});
 unsigned valid=0,busy=0;
 for(int i=0;i<100000;++i){lift_terminal_gpu_snapshot(out,sizeof out);if(strstr(out,"gpu_state=unavailable")){++busy;continue;}++valid;assert(strstr(out,"gpu_valid=1"));assert(strstr(out,"total=0 host_visible=0") || strstr(out,"total=123 host_visible=123"));assert(strstr(out,"gc_mode=0"));}
 stop=true;writer.join();assert(valid);assert(T514::Capture().total_committed==0);
 {T514::BudgetLock lock;char small[32];assert(lift_terminal_gpu_snapshot(small,sizeof small)==31 && strstr(small,"truncated=1"));assert(lift_terminal_gpu_snapshot(nullptr,0)==0);}
 printf("PASS caller-held lock, other-thread lock, diag OFF, 100000 coherent attempts (%u valid, %u unavailable), truncation\\n",valid,busy);
}
'''
(O/'check1451.cpp').write_text(cpp)
subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-pthread','-fsanitize=address,undefined','-I'+str(s),str(O/'check1451.cpp'),'-o','/tmp/t1451-check'],check=True)
result=subprocess.run(['timeout','20','/tmp/t1451-check'],capture_output=True,text=True);(O/'injection-tests.log').write_text(result.stdout+result.stderr);assert result.returncode==0,result.stderr;print(result.stdout)
import sys,json,hashlib,subprocess
from pathlib import Path
def members(p):
 b=p.read_bytes();assert b[:8]==b'!<arch>\n';pos=8;table=b'';out={}
 while pos<len(b):
  h=b[pos:pos+60];n=int(h[48:58]);name=h[:16].decode().strip();data=b[pos+60:pos+60+n];pos+=60+n+n%2
  if name=='//':table=data;continue
  if name=='/':continue
  name=table[int(name[1:]):].split(b'/\n')[0].decode() if name.startswith('/') else name.rstrip('/')
  assert name not in out;out[name]=hashlib.sha256(data).hexdigest()
 return out

a=members(B/'libshadps4_videocore_sw2.a');b=members(O/'libshadps4_videocore_sw2.a');changed=[n for n in a if a[n]!=b[n]];assert len(changed)==1 and 'buffer.cpp.o' in changed[0]
for p in (B/'source').iterdir():
 if p.is_file() and p.name not in ['t196_buffer_diag.cpp','terminal_gpu.h']:assert p.read_bytes()==(s/p.name).read_bytes(),p.name
P='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
sections=subprocess.check_output([P+'readelf','-SW',str(O/changed[0])],text=True);assert '.gnu.lto_' not in sections
(O/'provider-disassembly.txt').write_text(subprocess.check_output([P+'objdump','-drC','--disassemble=lift_terminal_gpu_snapshot',str(O/changed[0])],text=True))
(O/'verification.json').write_text(json.dumps(dict(status='PASS',changed_vs_blocked=changed,unchanged=len(a)-1,protected_sources='byte-identical including t514_budget.h',tests='ASan UBSan; same-thread lock, other-thread lock, 100000 concurrent attempts, diagnostic OFF'),indent=2))
print('PASS one changed Switch object, no LTO, protected sources identical')
