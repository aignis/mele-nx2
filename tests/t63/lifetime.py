#!/usr/bin/env python3
# Reuse production scheduler/Wait/tracker extraction from the original T63 bank.
from pathlib import Path
import subprocess
r=Path(__file__).resolve().parents[2]
scope={'__file__':str(r/'tests/t63/run.py')}
source=(r/'tests/t63/run.py').read_text()
exec(compile(source.split("(out/'probe.cpp').write_text(text)")[0],str(r/'tests/t63/run.py'),'exec'),scope)
out=r/'out/t63/lifetime';out.mkdir(parents=True,exist_ok=True)
vc=r/'renderer/switch_videocore'
cpp=scope['text'].replace('int main(){','int t63_original_checks(){',1)
cpp+='\nextern "C" void t63_lifetime_mode(int on){assert(!t8_diag_set(T8_DIAG_BINK_FINISH,on));}\nextern "C" void t63_lifetime_submit(unsigned active,unsigned waits){\n assert(unsigned(t537_bink_active())==active);\n auto n=T63::waits.load();MasterSemaphore m;static u64 tick=1000;\n Submit(m,++tick);assert(T63::waits==n+waits&&unsigned(m.calls)==waits);\n}\nextern "C" void t63_lifetime_totals(unsigned o,unsigned c,unsigned e,unsigned w){\n assert(T63::opens==o&&T63::closes==c&&T63::eligible==e&&T63::waits==w);\n}\n'
(out/'scheduler.cpp').write_text(cpp)
shim=(r/'runtime/bare/libc_shims.c').read_text().replace('#if !defined(__aarch64__) && !defined(ME1_SERVICE_TEST)','#if !defined(ME1_SERVICE_TEST)')
(out/'shim.c').write_text(shim)
fixture=(r/'tests/t63/fios.c').read_text().replace('#include "../../runtime/bare/libc_shims.c"','#include "shim.c"')
(out/'fios.c').write_text(fixture)
(out/'lifetime.c').write_text((r/'tests/t63/lifetime.c').read_text())
cross=Path('/home/icasula/e1-t670-audio-lock/out/t670/toolchain/usr/bin/aarch64-linux-gnu-g++-13')
for arch,cc,cxx,extra,runner in [
 ('host','gcc','g++',[],[]),
 ('aarch64','aarch64-linux-gnu-gcc',str(cross),['-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-B/usr/aarch64-linux-gnu/bin/','-B/usr/aarch64-linux-gnu/lib/','-L'+str(cross.parents[1]/'lib/gcc-cross/aarch64-linux-gnu/13'),'-L/usr/aarch64-linux-gnu/lib','-isystem','/usr/aarch64-linux-gnu/include','-static'],['qemu-aarch64-static'])]:
 obj=out/(arch+'.o');exe=out/arch
 common=['-O2','-pthread','-ffunction-sections','-fdata-sections']
 cmds=[[cc,*extra,*common,'-DME1_FIOS_TEST','-I'+str(r/'runtime/bare'),'-c',str(out/'lifetime.c'),'-o',str(obj)],
       [cxx,*extra,*common,'-std=c++20','-I'+str(vc/'include'),'-I'+str(vc/'abi'),'-I'+str(r/'runtime/switch/source'),'-I'+str(r/'runtime/include'),str(out/'scheduler.cpp'),str(vc/'diagnostics/t8_diag_switches.cpp'),str(obj),'-Wl,--gc-sections','-o',str(exe)]]
 for cmd in cmds:
  q=subprocess.run(cmd,capture_output=True,text=True)
  with (out/(arch+'-build.log')).open('a') as f:f.write(q.stdout+q.stderr)
  assert q.returncode==0,q.stderr[-3000:]
 q=subprocess.run([*runner,str(exe)],capture_output=True,text=True,timeout=20)
 (out/(arch+'.log')).write_text(q.stdout+q.stderr)
 assert q.returncode==0,q.stdout+q.stderr
 print(arch,q.stdout.splitlines()[-1],flush=True)
