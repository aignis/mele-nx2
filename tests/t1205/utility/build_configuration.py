from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parents[3];O=R/'out/t1205';P=R/'runtime/switch/profiler';T=R/'tests/t1205';commands=[]
def run(c,name):
 commands.append(list(map(str,c)))
 v=subprocess.run(c,capture_output=True,text=True);(O/name).write_text(v.stdout+v.stderr);assert not v.returncode,v.stderr
flags=['-O2','-g','-DPF_RECORDS=8192','-DPF_DEPTH=512','-I'+str(P)]
run(['aarch64-linux-gnu-gcc',*flags,'-static','-pthread',P/'profiler.c',P/'bridge.S',O/'fixture.s',T/'fixture_wrapper.S',T/'gate.c','-o',O/'gate512'],'gate512-build.log')
for mode in ['0','1']:run(['qemu-aarch64-static',O/'gate512',mode],'gate512-'+mode+'.log')
run(['gcc',*flags,'-fsanitize=address,undefined','-fno-omit-frame-pointer','-pthread',P/'profiler.c',T/'portable.c',T/'gate.c','-o',O/'sanitized512'],'sanitized512-build.log');run([O/'sanitized512'],'sanitized512.log')
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';B=O/'utility/switch';B.mkdir(exist_ok=True)
for name in ['profiler.c','bridge.S']:run([cc+'gcc',*flags,'-march=armv8-a','-mtp=soft','-fPIE','-c',P/name,'-o',B/(name+'.o')],name+'.512-compile.log')
run([cc+'ar','rcs',B/'libguest_profiler.a',B/'profiler.c.o',B/'bridge.S.o'],'library512.log')
(O/'utility/configuration.json').write_text(json.dumps(dict(depth=512,records=8192,commands=commands),indent=2));print('PASS configured512depth QEMU OFF/ON, ASan/UBSan and Switch softTLS PIE library')
