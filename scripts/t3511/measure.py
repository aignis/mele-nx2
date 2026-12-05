"""Measure the real frozen OFF Packet path on native Linux; never a Switch timing claim."""
from pathlib import Path
import subprocess,tarfile,io,json,hashlib,statistics,time,shutil
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3511');O.mkdir(exist_ok=True)
B=Path('/tmp/me1-build/t3511');B.mkdir(parents=True,exist_ok=True)
c='a3d66b3aa57726153febe1db1685e85bf1ea87c5';g=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
paths=['runtime/switch/source','renderer/base133/layers/01']
raw=subprocess.check_output(g+['archive',c,*paths]);(O/'sources.tar').write_bytes(raw)
with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(B,filter='data')
code=r'''#include "t3018_profile.h"
#include <chrono>
#include <cstdio>
#include <atomic>
#include <cstdlib>
extern "C" uint64_t lift_capture_marker_tramo(){abort();}
extern "C" uint64_t lift_capture_reserved_id(){abort();}
extern "C" uint64_t lift_capture_reserved_generation(){abort();}
extern "C" unsigned lift_capture_phase(){abort();}
extern "C" unsigned lift_capture_phase_revision(){abort();}
std::atomic<bool> hypothetical_gate{false};
__attribute__((noinline)) void real(unsigned h){T3018::Packet p(0,h);asm volatile("":::"memory");}
__attribute__((noinline)) void empty(unsigned h){asm volatile(""::"r"(h):"memory");}
__attribute__((noinline)) void gated(unsigned h){if(hypothetical_gate.load(std::memory_order_acquire))real(h);else asm volatile(""::"r"(h):"memory");}
int main(){using C=std::chrono::steady_clock;constexpr int N=3000000;for(int warm=0;warm<3;++warm)for(int i=0;i<N;++i)real(0xc0002000);for(int k=0;k<15;++k){auto run=[&](auto f){auto a=C::now();for(int i=0;i<N;++i)f(0xc0002000);return double(std::chrono::duration_cast<std::chrono::nanoseconds>(C::now()-a).count())/N;};double a,b,e;if(k%2){b=run(gated);a=run(real);}else{a=run(real);b=run(gated);}e=run(empty);printf("%.9f %.9f %.9f\n",a,b,e);}}
'''
(B/'bank.cpp').write_text(code)
sources=[B/'runtime/switch/source/t2736'/p for p in ['profile.cpp','cpu_sample.cpp','capture.cpp']]
cmd=['clang++-19','-std=c++23','-O2','-pthread','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-I'+str(B/'renderer/base133/layers/01'),str(B/'bank.cpp'),*map(str,sources),'-o',str(B/'bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-5000:]
p=subprocess.run([str(B/'bank')],capture_output=True,text=True,timeout=60);(O/'timing.log').write_text(p.stdout+p.stderr);assert p.returncode==0
rows=[list(map(float,x.split())) for x in p.stdout.splitlines()];ds=[a-b for a,b,e in rows]
r=dict(source_commit=c,command=cmd,host=subprocess.check_output(['uname','-a'],text=True).strip(),rows_ns_per_packet=rows,median_saved_ns_per_packet=statistics.median(ds),range_saved_ns_per_packet=[min(ds),max(ds)],median_real_ns_per_packet=statistics.median(x[0] for x in rows),limits=['Native Linux host, not Switch ARM execution; no frequency scaling extrapolation','Hypothetical OFF gate uses atomic load; no candidate implementation compiled','Real production Packet/profile/sampler/capture definitions; capture never activated; five clock-context dependencies are abort traps and must remain unreachable','Paired spread is within-host variability, not Switch confidence interval'])
shutil.copyfile(B/'bank',O/'bank.elf');shutil.copyfile(B/'bank.cpp',O/'bank.cpp');r['sha256']={n:hashlib.sha256((O/n).read_bytes()).hexdigest() for n in ['sources.tar','bank.elf','bank.cpp','timing.log']}
(O/'microbank.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))

