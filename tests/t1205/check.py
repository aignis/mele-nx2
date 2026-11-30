from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;O=R/'out/t1205';P=R/'runtime/switch/profiler'
def run(cmd,name):
 v=subprocess.run([str(x) for x in cmd],capture_output=True,text=True);(O/name).write_text(v.stdout+v.stderr);assert not v.returncode,(name,v.stderr[-2000:]);print(name,'PASS',flush=True)
run(['python3',T/'build.py'],'build-all.log');run(['python3',T/'abi.py'],'abi-all.log')
run(['gcc','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-pthread','-I'+str(P),P/'profiler.c',T/'portable.c',T/'gate.c','-o',O/'sanitized'],'sanitizer-build.log')
run([O/'sanitized'],'sanitizer.log')
run(['python3',T/'overlay.py',R,O/'runtime'],'overlay.log')
flags=['-O2','-g','-march=armv8-a','-mtp=soft','-fPIE','-D__SWITCH__','-DLIFT_NATIVE_2CORE','-DLIFT_SYNC_CHECKS','-DLIFT_T73_SIX_CORE','-DLIFT_NOLOG','-DME1_FAST_HLE=1','-DLIFT_NAME=profiler','-DLIFT_STOP=0','-DLIFT_FAULT=0','-DLIFT_TRACE_RING=0','-DLIFT_TRACE_FULL=0']
for d in [P,R/'runtime/switch/source',R/'runtime/bare',Path('/opt/devkitpro/libnx/include'),Path('/opt/devkitpro/libounce/include'),Path('/opt/devkitpro/portlibs/switch/include')]:flags+=['-I'+str(d)]
for source in list((O/'runtime').glob('*.c'))+list((O/'runtime').glob('*.S')):
 run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc',*flags,'-c',source,'-o',O/(source.stem+'.o')],source.name+'.compile.log')
# Transformation negatives must invalidate before a potentially nonlocal transfer.
from transform import transform
for instruction in ['blr x16','bl _recomp_guest_do_longjmp','ret x17','br x16','eret','brk #0','b _unknown','b.eq _fn_0x100']:
 out,c=transform('_fn_0x100:\n    '+instruction+'\n');assert c['unknown']==1,instruction
# Guest CPU ABI remains identical because no profiler state enters LiftGuestContext.
assert (R/'runtime/bare/guest_context.h').read_bytes()==subprocess.check_output(['git','show','f3d2e32a:runtime/bare/guest_context.h'],cwd=R)
print('PASS independent transfer negatives, Switch overlays, sanitizers, integrated QEMU and ABI',flush=True)
