"""Recheck added counters/dispatch telemetry with the established T2581 bank."""
from pathlib import Path
import subprocess,fcntl,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2597-thor-tree';P=R/'out/t2581-calls-02';B=Path('/tmp/me1-build/t2597/qemu');B.mkdir(parents=True,exist_ok=False)
old=(P/'bridge.S').read_text();old=old[old.index('.global run_original'):]
(B/'bridge.S').write_text((O/'bridge.S').read_text()+'\n.text\n'+old)
source=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','b2f9dbf7:tests/t2581/bank.cpp']);(B/'bank.cpp').write_bytes(source)
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-static','-O2','-fno-exceptions','-fno-rtti','-march=armv8.4-a','-I'+str(P)]
commands=[]
def run(n,cmd):
 commands.append(list(map(str,cmd)))
 with (O/(n+'.log')).open('w')as f:subprocess.run(list(map(str,cmd)),check=True,stdout=f,stderr=subprocess.STDOUT,timeout=240)
run('qemu-bridge-build',cc+['-c',B/'bridge.S','-o',B/'bridge.o'])
run('qemu-link',cc+[B/'bank.cpp',O/'production.o',O/'adapter.o',B/'bridge.o',P/'dispatch_guest.S.o','-o',O/'instrumented-bank.elf'])
with open('/home/icasula/qemu-bank.lock','a')as lock:
 fcntl.flock(lock,fcntl.LOCK_EX);run('qemu-production',['qemu-aarch64-static','-cpu','max',O/'instrumented-bank.elf'])
(O/'qemu-receipt.json').write_text(json.dumps(dict(status='PASS',commands=commands,elf_sha256=hashlib.sha256((O/'instrumented-bank.elf').read_bytes()).hexdigest(),production_object_sha256=hashlib.sha256((O/'production.o').read_bytes()).hexdigest(),log=(O/'qemu-production.log').read_text()),indent=2))
print('QEMU_INSTRUMENTED_BANK_PASS',flush=True)
