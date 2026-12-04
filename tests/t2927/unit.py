from pathlib import Path
import subprocess,sys
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2927');M=O/'module/tests/t2548/historical';C=M/'cmd/shlunit';C.mkdir(exist_ok=True)
s=(W/'tests/t2873/corpus.go').read_text().replace('func main(){','func corpusMain(){',1);(C/'main.go').write_text(s)
(C/'fixture.go').write_bytes((W/'tests/t2927/shifts.go').read_bytes())
subprocess.run(['C:/Program Files/Go/bin/go.exe','run','-mod=vendor','./cmd/shlunit',str(O/'shift-step.cpp')],cwd=M,check=True)
(O/'flags-bank.cpp').write_bytes((W/'tests/t2927/flags-bank.cpp').read_bytes())
linux=lambda p:'/mnt/v/'+str(p.resolve()).replace('\\','/')[3:]
def run(label,args):
 r=subprocess.run(['wsl','-d','Ubuntu','--',*args],capture_output=True);(O/(label+'.stdout')).write_bytes(r.stdout);(O/(label+'.stderr')).write_bytes(r.stderr);assert r.returncode==0,r.stderr.decode();print(r.stdout.decode())
run('unit-build-x86',['g++','-std=c++17','-O2','-DGENERATE_ORACLE','-I'+linux(O),linux(O/'flags-bank.cpp'),'-o',linux(O/'oracle.elf')])
run('unit-x86',[linux(O/'oracle.elf'),linux(O/'oracle.bin')])
run('unit-build-arm',['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-O2','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-static','-I'+linux(O),linux(O/'flags-bank.cpp'),linux(O/'shift-step.cpp'),'-o',linux(O/'flags.elf')])
for n in range(2):run('unit-qemu-'+str(n),['qemu-aarch64-static','-cpu','max',linux(O/'flags.elf'),linux(O/'oracle.bin')])
