"""WSL: real Switch runtime_thread/libnx thread regression under hosrun; not Horizon."""
import argparse,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--hosrun',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
sdk=Path('/opt/devkitpro');cc=sdk/'devkitA64/bin/aarch64-none-elf-gcc'
objects=['bare_guest_context','bare_guest_context_asm','lift_threads','sw_threads_asm','sw_trampoline','bare_guest_call','bare_dispatch_guest','lift_dispatch_support','lift_cpu_fault']
build=root/'runtime/switch/build-RUNTIME-THREAD-CTX';build.mkdir(exist_ok=True);commands=[]
def run(args,log,timeout=120):
 args=list(map(str,args));commands.append(args);r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
 log.write_bytes(r.stdout)
 if r.returncode:raise RuntimeError((args[0],r.returncode,r.stdout.decode(errors='replace')[-3000:]))
 return r.stdout
run(['make','-B','-C',build,'-f',root/'runtime/switch/Makefile.runtime-lift','TOPDIR='+str(root/'runtime/switch'),'DEPSDIR='+str(build),'GFX=1','GFX_TARGET=RUNTIME-THREAD-CTX','NORING=1','DEFINES=-DLIFT_NOLOG']+[s+'.o' for s in objects],out/'make.txt')
flags=['-O2','-g','-D__SWITCH__','-DLIFT_NOLOG','-DLIFT_GFX','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-ffunction-sections','-fdata-sections','-I'+str(sdk/'libounce/include'),'-I'+str(sdk/'libnx/include'),'-I'+str(root/'runtime/bare'),'-I'+str(root/'runtime/switch/source')]
results={}
for case in ['fixed','omit-activation']:
 d=out/case;d.mkdir();(d/'sdmc').mkdir()
 source=(root/'runtime/switch/source/runtime_lift.c').read_text()
 if case!='fixed':
  assert source.count('    me1_threads_activate_main();')==1
  source=source.replace('    me1_threads_activate_main();','    /* negative: omit runtime OS-thread activation */')
 (d/'runtime_lift.c').write_text(source)
 test=(root/'runtime/switch/test/test_runtime_thread_context.c').read_text().replace('../source/runtime_lift.c',str(d/'runtime_lift.c'))
 (d/'probe.c').write_text(test)
 run([cc]+flags+['-c',d/'probe.c','-o',d/'probe.o'],d/'compile.txt')
 run([cc]+flags+['-c',root/'runtime/switch/test/runtime_thread_context.S','-o',d/'probe_asm.o'],d/'compile-asm.txt')
 cmd=[cc,'-specs='+str(sdk/'libnx/switch.specs')]+flags+['-Wl,--gc-sections,-Map,'+str(d/'probe.map'),d/'probe.o',d/'probe_asm.o']+[build/(s+'.o') for s in objects]+['-L'+str(sdk/'libounce/lib'),'-L'+str(sdk/'libnx/lib'),'-L'+str(sdk/'portlibs/switch2/lib'),'-lkaihen','-lnx','-o',d/'probe.elf']
 run(cmd,d/'link.txt')
 nm=run([sdk/'devkitA64/bin/aarch64-none-elf-nm',d/'probe.elf'],d/'symbols.txt');assert b' consoleInit' not in nm
 if b' __arm_tpidr2_save' in nm:run([sys.executable,root/'scripts/patch_replay_libgcc.py',d/'probe.elf',d/'patched.elf'],d/'patch.txt')
 else:shutil.copyfile(d/'probe.elf',d/'patched.elf')
 run(['nacptool','--create','Runtime Thread Context','me1-sw2','1.0',d/'probe.nacp'],d/'nacp.txt')
 run(['elf2nro',d/'patched.elf',d/'probe.nro','--nacp='+str(d/'probe.nacp')],d/'nro.txt')
 run([sys.executable,root/'scripts/check_nro.py',d/'probe.nro',d/'patched.elf'],d/'static.txt')
 run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',a.hosrun.resolve(),'--sdmc',d/'sdmc',d/'probe.nro'],d/'hosrun.txt',45)
 report=(d/'sdmc/runtime-thread-context.txt').read_text()
 import re
 m=re.search(r'RUNTIME_THREAD_CONTEXT checks=(\d+) failures=(\d+) fiber_visits=1 done=1 ui_tid=([0-9a-f]+) runtime_tid=([0-9a-f]+)',report)
 assert m and m[3]!=m[4],report
 failures=int(m[2]);assert (failures==0)==(case=='fixed'),report
 if case!='fixed':assert 'RUNTIME_THREAD_FAIL entry uses scheduler main, not thread fallback' in report
 results[case]={'checks':int(m[1]),'failures':failures,'distinct_OS_threads':True,'nro_sha256':hashlib.sha256((d/'probe.nro').read_bytes()).hexdigest()}
(out/'results.json').write_text(json.dumps({'environment':'hosrun/QEMU; Horizon pending','cases':results,'commands':commands,'artifacts':{str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in out.rglob('*') if f.is_file()}},indent=2)+'\n')
print('REAL_RUNTIME_THREAD_CONTEXT_PASS',results)
