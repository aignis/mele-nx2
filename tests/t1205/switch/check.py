from pathlib import Path
import subprocess,json,hashlib,sys
R=Path(__file__).resolve().parents[3];T=Path(__file__).resolve().parent;P=R/'runtime/switch/profiler';O=R/'out/t1205/switch';O.mkdir(parents=True,exist_ok=True)
def run(cmd,name):
 v=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/(name+'.log')).write_text(v.stdout+v.stderr);assert not v.returncode,(name,v.stderr[-3000:]);print(name,'PASS',flush=True)
f=['-O2','-g','-Wall','-Wextra','-Werror','-DPF_DEPTH=512','-DPF_RECORDS=8192','-I'+str(P)]
run(['aarch64-linux-gnu-gcc',*f,'-static',P/'profiler.c',P/'capture.c',T/'gate.c','-o',O/'gate'],'build-gate')
for mode in range(5):run(['qemu-aarch64-static',O/'gate',mode,O/('capture-'+str(mode)+'.bin')],'qemu-'+str(mode))
for mode in [1,3]:
 run(['python3',T/'decode.py',O/('capture-'+str(mode)+'.bin')],'decode-'+str(mode))
 result=json.loads((O/('decode-'+str(mode)+'.log')).read_text());assert result['status']==('complete' if mode==1 else 'partial_or_failed')
(O/'torn.bin').write_bytes((O/'capture-1.bin').read_bytes()[:-160])
run(['python3',T/'decode.py',O/'torn.bin'],'decode-torn')
assert json.loads((O/'decode-torn.log').read_text())['status']=='partial_or_failed'
# Reuse full GPR/SIMD/NZCV/FPCR/FPSR ABI gate, with actual new core and measured capacities.
sys.path.insert(0,str(R/'tests/t1205'));from transform import transform
(O/'fixture.s').write_text(transform((T.parent/'fixture.s').read_text(),{'fixture_sample'})[0])
run(['aarch64-linux-gnu-gcc',*f,'-static','-pthread',P/'profiler.c',P/'bridge.S',O/'fixture.s',T.parent/'fixture_wrapper.S',T.parent/'gate.c','-o',O/'abi-gate'],'build-abi-gate')
for mode in [0,1]:run(['qemu-aarch64-static',O/'abi-gate',mode],'abi-'+str(mode))
run(['gcc',*f,'-fsanitize=address,undefined','-fno-omit-frame-pointer',P/'profiler.c',P/'capture.c',T/'gate.c','-o',O/'sanitized'],'sanitizer-build')
for mode in range(5):run([O/'sanitized',mode],'sanitizer-'+str(mode))
# Run actual Switch task lifecycle under QEMU with a pthread OS shim.
for on in [False,True]:
 af=f+['-I'+str(T/'fake'),'-I/home/icasula/e2-t72-all-in-one/runtime/bare']
 af+=['-DPF_BUILD_ENABLE=1'] if on else ['-DTEST_OFF']
 binary=O/('adapter-on' if on else 'adapter-off')
 run(['aarch64-linux-gnu-gcc',*af,'-static','-pthread',P/'profiler.c',P/'capture.c',P/'switch_capture.c','/home/icasula/e2-t72-all-in-one/runtime/bare/guest_context.c',T/'adapter_gate.c','-o',binary],binary.name+'-build')
 for mode in ([1,2,3,4] if on else [0]):run(['qemu-aarch64-static',binary,mode],binary.name+'-'+str(mode))
source=Path('/home/icasula/e2-t72-all-in-one');build=Path('/home/icasula/e2-t1008-nro84/runtime/switch/build-84-object-wakes-ME1')
run(['python3',T/'overlay.py',source,build,O/'overlay'],'effective-overlay')
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';flags=f+['-march=armv8-a','-mtp=soft','-fPIE','-D__SWITCH__','-DLIFT_NATIVE_2CORE','-DLIFT_SYNC_CHECKS','-DLIFT_T73_SIX_CORE','-DLIFT_NOLOG','-DME1_FAST_HLE=1','-DLIFT_NAME=profiler','-DLIFT_STOP=0','-DLIFT_FAULT=0','-DLIFT_TRACE_RING=0','-DLIFT_TRACE_FULL=0']
# Effective runtime flags preserved; warnings in pre-existing sources are not errors.
flags.remove('-Werror')
for path in [P,source/'runtime/switch/source',source/'runtime/bare',Path('/opt/devkitpro/libounce/include'),Path('/opt/devkitpro/portlibs/switch/include')]:flags+=['-I'+str(path)]
objects=[]
for src in [P/'profiler.c',P/'bridge.S',P/'capture.c',P/'switch_capture.c']:
 out=O/(src.name+'.o');run([cc+'gcc',*flags,'-c',src,'-o',out],src.name+'-switch');objects.append(out)
run([cc+'ar','rcs',O/'libguest_profiler_switch.a',*objects],'switch-library')
for src in (O/'overlay').iterdir():
 if src.suffix in ['.c','.S']:run([cc+'gcc',*flags,'-c',src,'-o',O/(src.name+'.o')],src.name+'-effective-switch')
# Exercise the exact effective84 durable writer with its real overlay extension.
raw=(source/'runtime/switch/source/lift_session.c').read_text();begin=raw.index('static int raw_record(');end=raw.index('/* Tiny formatter',begin)
(O/'raw_record.inc').write_text(raw[begin:end]);(O/'writer.inc').write_bytes((T/'writer.inc').read_bytes())
run(['aarch64-linux-gnu-gcc','-static','-O2','-I'+str(O),T/'writer_gate.c','-o',O/'writer-gate'],'writer-build')
for mode in range(3):run(['qemu-aarch64-static',O/'writer-gate',mode],'qemu-writer-'+str(mode))
run(['python3',T.parent/'abi.py'],'full-abi')
# Explicit ON build has same independent settings and no OS sampler coupling.
run([cc+'gcc',*flags,'-DPF_BUILD_ENABLE=1','-DPF_DELAY_SECONDS=30','-DPF_DURATION_SECONDS=30','-c',P/'switch_capture.c','-o',O/'switch_capture-on.o'],'explicit-on-switch')
run([cc+'ar','rcs',O/'libguest_profiler_switch-on.a',*[x for x in objects if x.name!='switch_capture.c.o'],O/'switch_capture-on.o'],'switch-library-on')
(O/'commands.json').write_text(json.dumps(dict(flags=flags,depth=512,records=8192,hz=100,default='OFF',delay_seconds=30,duration_seconds=30),indent=2))
print('PASS integrated Switch configuration, QEMU, ABI, sanitizers, effective84 overlay compilation')
