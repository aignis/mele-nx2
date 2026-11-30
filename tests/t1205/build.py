from pathlib import Path
import subprocess,json,sys
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;P=R/'runtime/switch/profiler';O=R/'out/t1205';O.mkdir(parents=True,exist_ok=True)
from transform import transform
s,c=transform((T/'fixture.s').read_text(), {'fixture_sample'});(O/'fixture.s').write_text(s)
def run(cmd,name):
 p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert not p.returncode,(name,p.stderr[-2000:]);print(name,p.stdout[-200:].strip())
flags=['-O2','-g','-Wall','-Wextra','-Werror','-I'+str(P)]
run(['aarch64-linux-gnu-gcc',*flags,'-static','-pthread',P/'profiler.c',P/'bridge.S',O/'fixture.s',T/'fixture_wrapper.S',T/'gate.c','-o',O/'gate'],'build.log')
for v in ['0','1']:run(['qemu-aarch64-static',O/'gate',v],'qemu-'+v+'.log')
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
for name in ['profiler.c','bridge.S']:run([cc+'gcc',*flags,'-march=armv8-a','-mtp=soft','-fPIE','-ffunction-sections','-c',P/name,'-o',O/(name+'.o')],name+'.log')
run([cc+'ar','rcs',O/'libguest_profiler.a',O/'profiler.c.o',O/'bridge.S.o'],'archive.log')
