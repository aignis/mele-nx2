from pathlib import Path
import subprocess,json,shutil,hashlib
R=Path(__file__).resolve().parents[2];T=R/'tests/t1281';P=R/'runtime/switch/profiler';O=R/'out/t1281';O.mkdir(parents=True,exist_ok=True)
B=Path('/home/icasula/e2-t1214-profiler');C=Path('/home/icasula/e2-t1257-profiler107')
commands=[]
def run(cmd,name):
 cmd=list(map(str,cmd));commands.append(cmd);v=subprocess.run(cmd,capture_output=True,text=True);(O/(name+'.log')).write_text(v.stdout+v.stderr);assert not v.returncode,(name,v.stderr[-2000:],v.stdout[-2000:]);print(name,'PASS',flush=True);return v.stdout
f=['-O2','-g','-Wall','-Wextra','-Werror','-DPF_DEPTH=512','-DPF_RECORDS=8192','-I'+str(P)]
run(['aarch64-linux-gnu-gcc',*f,'-static','-pthread',P/'profiler.c',T/'registry_gate.c','-o',O/'registry'],'registry-build')
run(['qemu-aarch64-static',O/'registry'],'registry-qemu')
run(['gcc',*f,'-pthread','-fsanitize=address,undefined',P/'profiler.c',T/'registry_gate.c','-o',O/'sanitized'],'registry-sanitized-build')
run([O/'sanitized'],'registry-sanitized')
af=f+['-static','-pthread','-DPF_BUILD_ENABLE=1','-DPF_DELAY_SECONDS=210','-DPF_DURATION_SECONDS=45','-I'+str(T/'fake'),'-I'+str(B/'runtime/bare')]
run(['aarch64-linux-gnu-gcc',*af,P/'profiler.c',P/'capture.c',P/'switch_capture.c',P/'bridge.S',T/'effective107/guest_context.c',T/'hooks.S',T/'adapter_gate.c','-o',O/'adapter'],'adapter-build')
for mode in [1,5]:run(['qemu-aarch64-static','-cpu','max',O/'adapter',mode],'adapter-qemu-'+str(mode))
# Reuse the established complete hook ABI gate with the changed core.
import sys
sys.path.insert(0,str(B/'tests/t1205'));from transform import transform
(O/'fixture.s').write_text(transform((B/'tests/t1205/fixture.s').read_text(),{'fixture_sample'})[0])
run(['aarch64-linux-gnu-gcc',*f,'-static','-pthread',P/'profiler.c',P/'bridge.S',O/'fixture.s',B/'tests/t1205/fixture_wrapper.S',B/'tests/t1205/gate.c','-o',O/'abi-gate'],'abi-build')
for mode in [0,1]:run(['qemu-aarch64-static','-cpu','max',O/'abi-gate',mode],'abi-qemu-'+str(mode))
recipe=json.loads((C/'out/t1257/recipe.json').read_text());cc=recipe['compile_adapter'][0];ar=cc.replace('gcc','ar');objdump=cc.replace('gcc','objdump')
# Exact effective 107 adapter command, replacing only source, include and output.
a=recipe['compile_adapter'];flags=a[1:a.index('-c')];flags=['-I'+str(P)]+flags
lib=O/'library';lib.mkdir(exist_ok=True)
coreflags=f+['-march=armv8-a','-mtp=soft','-fPIE','-D__SWITCH__']
run([cc,*coreflags,'-c',B/'runtime/switch/profiler/profiler.c','-o',O/'profiler-control.o'],'profiler-control-switch')
for name in ['profiler.c.o','switch_capture.c.o']:
 src=P/name[:-2];run([cc,*(coreflags if name=='profiler.c.o' else flags),'-c',src,'-o',lib/name],name+'-switch')
for name in ['bridge.S.o','capture.c.o']:shutil.copy2(C/'out/t1257/library'/name,lib/name)
run([ar,'rcs',O/'libguest_profiler_switch.a',*[lib/n for n in ['profiler.c.o','bridge.S.o','capture.c.o','switch_capture.c.o']]],'archive')
a=json.loads((B/'out/t1214/runtime-commands.json').read_text())['runtime_lift.o'];i=a.index('-c');flags=['-I'+str(P)]+a[1:i]
# Drop dependency output path from original producer.
if '-MF' in flags:
 j=flags.index('-MF');del flags[j:j+2]
run([a[0],*flags,'-c',B/'out/t1214/overlay/runtime_lift.c','-o',O/'runtime_lift-control.o'],'runtime-control-switch')
def dis(p):return subprocess.check_output([objdump,'-dr',str(p)],text=True).splitlines()[2:]
assert dis(C/'out/t1257/library/profiler.c.o')==dis(O/'profiler-control.o'),'Profiler control differs'
reference=C/'runtime/switch/build-107-profiler-fixed-ME1/runtime_lift.o'
assert dis(reference)==dis(O/'runtime_lift-control.o'),'Effective 107 runtime control differs'
run([a[0],*flags,'-c',T/'effective107/runtime_lift.c','-o',O/'runtime_lift.o'],'runtime-candidate-switch')
(O/'runtime-control-disassembly.log').write_text('PASS control .text and relocations reproduce effective 107 object\n')
# Verify ABI bridge and capture are exactly the 107 members.
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert h(lib/'bridge.S.o')==recipe['library_members']['bridge.S.o']
assert h(lib/'capture.c.o')==recipe['library_members']['capture.c.o']
s=(T/'effective107/runtime_lift.c').read_text();assert s.index('pf_activate(NULL,0);')<s.index('tr = threadStart(&t);')
(O/'commands.json').write_text(json.dumps(commands,indent=2))
(O/'verification.json').write_text(json.dumps(dict(status='PASS',switch_control='text and relocations match 107',delay=210,duration=45,hz=100,fibers=64,scope='QEMU pthread Horizon shim and Switch object build; Horizon physical validation pending'),indent=2))
