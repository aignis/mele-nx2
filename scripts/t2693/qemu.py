"""Recheck counter-instrumented adapters against the existing independent banks."""
from pathlib import Path
import subprocess,fcntl,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2693-accepted';B=Path('/tmp/me1-build/t2693-qemu');B.mkdir(exist_ok=True,parents=True)
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-static','-O2','-fno-exceptions','-fno-rtti','-march=armv8.4-a','-nostdinc++','-nostdlib++']
commands=[]
def run(cmd,name):
 commands.append(list(map(str,cmd)))
 with (O/name).open('w')as f:subprocess.run(list(map(str,cmd)),check=True,stdout=f,stderr=subprocess.STDOUT,timeout=240)
lock=open('/home/icasula/qemu-bank.lock','w');fcntl.flock(lock,fcntl.LOCK_EX)
for task,rev,bank,extra in [('t2548','f8e50742','tests/t2548/bank.cpp',['-DT2548_NO_COVERAGE']),('t2686','c7694d54','tests/t2686/bank.cpp',[])]:
 data=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',rev+':'+bank]);(O/(task+'-bank.cpp')).write_bytes(data)
 if task=='t2548':
  run(cc+extra+['-I'+str(R/'out/t2548-c-emitter/pilot-07'),O/(task+'-bank.cpp'),R/'out/t2548-c-emitter/pilot-07/replay.o',O/'production.o',O/'adapter.o',O/'bridge.o','-o',O/(task+'-bank.elf')],task+'-link.log')
 else:
  # Retain isolated SHR adapters; main entry is exact new instrumented entry.
  a=(R/'out/t2686/adapter.S').read_text();main=(O/'adapter.S').read_text();main=main[main.index('.text',5):];a=main+a[a.index('.text',5):];(O/'qemu-adapter.S').write_text(a)
  run(cc+['-c',O/'qemu-adapter.S','-o',B/'adapter.o'],task+'-adapter.log')
  run(cc+[O/(task+'-bank.cpp'),R/'out/t2686/bridge.S.o',O/'production.o',B/'adapter.o',O/'bridge.o','-o',O/(task+'-bank.elf')],task+'-link.log')
 run(['qemu-aarch64-static','-cpu','max',O/(task+'-bank.elf')]+(['1']if task=='t2548'else[]),task+'-qemu.log');print((O/(task+'-qemu.log')).read_text(),flush=True)
(O/'qemu-receipt.json').write_text(json.dumps(dict(status='PASS',commands=commands,logs={t:(O/(t+'-qemu.log')).read_text()for t in ['t2548','t2686']}),indent=2))
