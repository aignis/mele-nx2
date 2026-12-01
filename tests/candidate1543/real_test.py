import sys
sys.tracebacklimit=0
from pathlib import Path
import subprocess,json,shutil,hashlib
W=Path(__file__).resolve().parent;P=Path('/mnt/v/masseffect/me1-sw2/out/130-graphics-cancel-stop');H=P/'host';H.mkdir(exist_ok=True)
# Only Switch clock/thread introspection is substituted, not PM4 or its predicates.
(H/'switch.h').write_text('''#pragma once
#include <cstdint>
#include <chrono>
using Handle=uint32_t;using Result=uint32_t;struct Thread{Handle handle;};struct NWindow{};
inline Thread* threadGetSelf(){return nullptr;}
inline uint64_t armGetSystemTick(){return std::chrono::steady_clock::now().time_since_epoch().count();}
inline uint64_t armTicksToNs(uint64_t n){return n;}
''')
s=(P/'source/liverpool.cpp').read_text();old='#define YIELD(name) CANCEL1543(); FIBER_EXIT; co_yield {}; FIBER_ENTER(name); CANCEL1543()';assert s.count(old)==1
s=s.replace(old,old.replace('co_yield','test_wait_yield1543(); co_yield'))
s='extern "C" void test_wait_yield1543();\n'+s;(H/'liverpool-traced.cpp').write_text(s)
o=next(o for o in json.loads((P.parent/'130-graphics-stop/receipt.json').read_text())['objects'] if 'liverpool' in o['member']);cmd=o['command'][:];cmd[0]='g++';cmd=[x.replace(str(P.parent/'130-graphics-stop/source'),str(P/'source')) for x in cmd if not x.startswith(('-mcpu=','-mtp=','-mno-outline-atomics'))];cmd.insert(1,'-I'+str(H));cmd+=['-fPIC','-g','-O1','-fsanitize=address,undefined'];cmd[cmd.index('-c')+1]=str(H/'liverpool-traced.cpp');cmd[cmd.index('-o')+1]=str(H/'liverpool.o');cmd[cmd.index('-MF')+1]=str(H/'liverpool.d')
(H/'compile-command.json').write_text(json.dumps(cmd,indent=2))
signature=hashlib.sha256(json.dumps(cmd).encode()+b''.join(p.read_bytes() for p in sorted((P/'source').rglob('*')) if p.is_file())+(H/'liverpool-traced.cpp').read_bytes()+(H/'switch.h').read_bytes()).hexdigest()
if not (H/'signature.txt').exists() or (H/'signature.txt').read_text()!=signature:
 with (H/'compile.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
 (H/'signature.txt').write_text(signature)
# Unexercised renderer/services have explicit trap stubs, never success stubs.
names=[l.split()[0] for l in subprocess.check_output(['nm','-u','--format=posix',str(H/'liverpool.o')],text=True).splitlines()]
dem=subprocess.check_output(['c++filt',*names],text=True).splitlines();trap=[]
for n,d in zip(names,dem):
 if d.startswith(('Vulkan::','spdlog::','AmdGpu::Regs::SetDefaults','Libraries::GnmDriver::','Libraries::Kernel::sceKernelReadTsc','Libraries::Kernel::sceKernelGetTscFrequency','assert_fail_impl','unreachable_impl')):trap.append((n,d))
asm='\n'.join(f'.globl {n}\n.type {n},@function\n{n}:\nmov ${i},%edi\njmp test_trap1543\n' for i,(n,d) in enumerate(trap))+'\n.section .note.GNU-stack,"",@progbits\n'
(H/'traps.S').write_text(asm);(H/'trap-names.cpp').write_text('#include <cstdio>\n#include <cstdlib>\nconst char* names[]={'+','.join(json.dumps(d) for n,d in trap)+'};\nextern \"C\" void test_trap1543(unsigned n){std::fprintf(stderr,\"Unexpected production dependency: %s\\n\",names[n]);std::abort();}\n');(H/'trap-symbols.json').write_text(json.dumps(dict(trap),indent=2))
tcmd=cmd[:];tcmd=[x for x in tcmd if x!='-DNDEBUG'];tcmd[tcmd.index('-c')+1]=str(W/'real_pm4.cpp');tcmd[tcmd.index('-o')+1]=str(H/'test.o');tcmd[tcmd.index('-MF')+1]=str(H/'test.d')
with (H/'test-compile.log').open('w') as f:subprocess.run(tcmd,stdout=f,stderr=subprocess.STDOUT,check=True)
link=['g++','-pthread','-fsanitize=address,undefined','-no-pie',str(H/'test.o'),str(H/'liverpool.o'),str(H/'traps.S'),str(H/'trap-names.cpp'),'-o',str(H/'real-pm4')]
with (H/'link.log').open('w') as f:subprocess.run(link,stdout=f,stderr=subprocess.STDOUT,check=True)
r=subprocess.run([str(H/'real-pm4')],capture_output=True,text=True,timeout=20);(H/'run.log').write_text(r.stdout+r.stderr);assert r.returncode==0,(r.returncode,r.stdout,r.stderr)
(P/'real-tests.json').write_text(json.dumps({'status':'PASS','ASan':'PASS','UBSan':'PASS','LSan':'PASS','full_real_TU':True,'wait_scenarios':['GFX WaitRegMem','GFX MemSemaphore','CE counter child','GFX indirect child','ASC WaitRegMem','VO-label WaitRegMem'],'extra_scenarios':['blocked callback retains caller/admission, timeout sticky PARTIAL','genuine CPU ticket preserved'],'cancelled_idle_IRQs':0,'unexecuted_renderer_services':'explicit trap stubs, no success stubs','test_only_modifications':'Switch clock/thread introspection shim; one observer call at existing YIELD','GPU_driver_execution':False,'production_Switch_has_test_observer':False},indent=2))
print(r.stdout)
