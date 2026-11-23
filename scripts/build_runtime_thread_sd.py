"""Build SD review package and run real runtime_thread regression in hosrun. No transfer."""
import argparse,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--hosrun',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
sdk=Path('/opt/devkitpro');cc=sdk/'devkitA64/bin/aarch64-none-elf-gcc'
objects=['bare_guest_context','bare_guest_context_asm','lift_threads','sw_threads_asm','sw_trampoline','bare_guest_call','bare_dispatch_guest','lift_dispatch_support','lift_cpu_fault']
build=out/'runtime-build';build.mkdir(exist_ok=False);commands=[]
def run(args,log,timeout=120):
 args=list(map(str,args));commands.append(args);r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
 log.write_bytes(r.stdout)
 if r.returncode:raise RuntimeError((args[0],r.returncode,r.stdout.decode(errors='replace')[-3000:]))
 return r.stdout
run(['make','-B','-C',build,'-f',root/'runtime/switch/Makefile.runtime-lift','TOPDIR='+str(root/'runtime/switch'),'DEPSDIR='+str(build),'BUILD='+build.name,'GFX=1','GFX_TARGET=RUNTIME-THREAD-CTX','NORING=1','DEFINES=-DLIFT_NOLOG']+[s+'.o' for s in objects],out/'make.txt')
flags=['-O2','-g','-D__SWITCH__','-DLIFT_NOLOG','-DLIFT_GFX','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-ffunction-sections','-fdata-sections','-I'+str(sdk/'libounce/include'),'-I'+str(sdk/'libnx/include'),'-I'+str(root/'runtime/bare'),'-I'+str(root/'runtime/switch/source'),'-I'+str(root/'runtime/switch/test')]
inputs={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for base in ['runtime/switch/source','runtime/bare','runtime/switch/test','scripts'] for f in (root/base).rglob('*') if f.is_file() and f.suffix in ['.c','.h','.S','.s','.py']}
inputs['runtime/switch/Makefile.runtime-lift']=hashlib.sha256((root/'runtime/switch/Makefile.runtime-lift').read_bytes()).hexdigest()
build_id='runtime-thread-sd-'+hashlib.sha256(json.dumps(inputs,sort_keys=True).encode()).hexdigest()[:16]
inputs['runtime/switch/Makefile.runtime-lift']=hashlib.sha256((root/'runtime/switch/Makefile.runtime-lift').read_bytes()).hexdigest()
(out/'sources').mkdir()
for name in inputs:
 dest=out/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/name,dest)
(out/'objects').mkdir()
for name in objects:shutil.copyfile(build/(name+'.o'),out/'objects'/(name+'.o'))
results={}
for case in ['fixed','omit-activation','quota']+['io-'+str(n) for n in range(1,11)]:
 d=out/case;d.mkdir();(d/'sdmc').mkdir()
 source=(root/'runtime/switch/source/runtime_lift.c').read_text()
 if case=='omit-activation':
  assert source.count('    me1_threads_activate_main();')==1
  source=source.replace('    me1_threads_activate_main();','    /* negative: omit runtime OS-thread activation */')
 (d/'runtime_lift.c').write_text(source)
 test=(root/'runtime/switch/test/test_runtime_thread_context.c').read_text().replace('../source/runtime_lift.c',str(d/'runtime_lift.c'))
 (d/'bank.c').write_text(test)
 wrapper=(root/'runtime/switch/test/test_runtime_thread_sd.c').read_text().replace('test_runtime_thread_context.c',str(d/'bank.c'))
 (d/'probe.c').write_text(wrapper)
 flags_case=flags+['-DRUNTIME_SD_WRAPPED','-DRUNTIME_BUILD_ID=\"'+build_id+'\"']
 if case=='quota':flags_case+=['-DRUNTIME_TEST_QUOTA']
 if case.startswith('io-'):flags_case+=['-DRUNTIME_REPORT_FAULT='+case[3:]]
 run([cc]+flags_case+['-c',d/'probe.c','-o',d/'probe.o'],d/'compile.txt')
 run([cc]+flags_case+['-c',root/'runtime/switch/test/runtime_thread_report.c','-o',d/'report.o'],d/'compile-report.txt')
 run([cc]+flags+['-c',root/'runtime/switch/test/runtime_thread_context.S','-o',d/'probe_asm.o'],d/'compile-asm.txt')
 cmd=[cc,'-specs='+str(sdk/'libnx/switch.specs')]+flags+['-Wl,--gc-sections,-Map,'+str(d/'probe.map'),d/'probe.o',d/'probe_asm.o',d/'report.o','-Wl,--wrap=printf,--wrap=puts']+[build/(s+'.o') for s in objects]+['-L'+str(sdk/'libounce/lib'),'-L'+str(sdk/'libnx/lib'),'-L'+str(sdk/'portlibs/switch2/lib'),'-lkaihen','-lnx','-o',d/'probe.elf']
 run(cmd,d/'link.txt')
 nm=run([sdk/'devkitA64/bin/aarch64-none-elf-nm',d/'probe.elf'],d/'symbols.txt');assert b' consoleInit' not in nm
 assert b' g_main_cpu' in nm and b' runtime_thread' in nm
 if b' __arm_tpidr2_save' in nm:run([sys.executable,root/'scripts/patch_replay_libgcc.py',d/'probe.elf',d/'patched.elf'],d/'patch.txt')
 else:shutil.copyfile(d/'probe.elf',d/'patched.elf')
 run(['nacptool','--create','Runtime Thread Context','me1-sw2','1.0',d/'probe.nacp'],d/'nacp.txt')
 run(['elf2nro',d/'patched.elf',d/'probe.nro','--nacp='+str(d/'probe.nacp')],d/'nro.txt')
 run([sys.executable,root/'scripts/check_nro.py',d/'probe.nro',d/'patched.elf'],d/'static.txt')
 run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',a.hosrun.resolve(),'--sdmc',d/'sdmc',d/'probe.nro'],d/'hosrun.txt',45)
 from check_runtime_thread_sd_report import validate
 dirs=list((d/'sdmc/me1-runtime-thread').glob('*'));assert len(dirs)==1
 report=(dirs[0]/'report.txt').read_text() if (dirs[0]/'report.txt').exists() else ''
 if case.startswith('io-'):
  assert not (dirs[0]/'complete.txt').exists()
  try:validate(dirs[0],build_id,False)
  except (ValueError,OSError):pass
  else:raise AssertionError('IO failure accepted')
 elif case=='omit-activation':
  try:validate(dirs[0],build_id,False)
  except ValueError:pass
  else:raise AssertionError('negative accepted')
  assert 'checks=22 failures=6' in report,report
 else:validate(dirs[0],build_id,case=='quota')
 results[case]={'report':str(dirs[0]),'nro_sha256':hashlib.sha256((d/'probe.nro').read_bytes()).hexdigest()}
 if case in ['fixed','quota']:
  delivery=out/'delivery/switch';delivery.mkdir(parents=True,exist_ok=True)
  shutil.copyfile(d/'probe.nro',delivery/('ME1-RUNTIME-THREAD-'+case.upper()+'-'+build_id[-16:]+'.nro'))
assert inputs=={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in inputs}
(out/'build-manifest.json').write_text(json.dumps({'build_id':build_id,'inputs':inputs,'status':'PREPARED_FOR_REVIEW_HORIZON_PENDING','transferred':False,'commands':commands,'cases':results},indent=2)+'\n')
(out/'results.json').write_text(json.dumps({'environment':'hosrun/QEMU; Horizon pending','cases':results,'commands':commands,'artifacts':{str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in out.rglob('*') if f.is_file()}},indent=2)+'\n')
print('RUNTIME_THREAD_SD_PACKAGE_PASS',build_id,results)
