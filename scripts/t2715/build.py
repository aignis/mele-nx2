"""WSL: python3 <checkout>/scripts/t2715/build.py <source-commit>. No linking/FTP."""
import hashlib,json,subprocess,sys,shutil,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[2]
repo=Path('/mnt/v/masseffect/me1-sw2')
out=repo/'out/t2715';out.mkdir(parents=True,exist_ok=True)
build=Path('/tmp/me1-build/t2715');build.mkdir(parents=True,exist_ok=True)
commit=sys.argv[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for p in (root/'scripts/t2715/source').iterdir():
 data=subprocess.check_output(['git','-C',str(repo),'show',commit+':scripts/t2715/source/'+p.name])
 if p.read_bytes()!=data:raise SystemExit('blob mismatch '+str(p))
 (out/'source').mkdir(exist_ok=True);shutil.copy2(p,out/'source'/p.name)
compiler='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++'
inc='/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include'
flags=['-std=gnu++23','-O2','-g','-D__SWITCH__','-DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Wno-missing-field-initializers','-I'+inc,'-I/opt/devkitpro/libounce/include','-I'+str(root/'scripts/t2715/source')]
objects=[]
for src in ['main.cpp','drv0.cpp']:
 obj=build/(Path(src).stem+'.o');receipt=out/(obj.stem+'-compile-receipt.json')
 cmd=[compiler,*flags,'-MMD','-MF',str(obj)+'.d','-c',str(root/'scripts/t2715/source'/src),'-o',str(obj)]
 wrapper=['python3',str(root/'scripts/t1987/compile_with_receipt.py'),'--object',str(obj),'--output-receipt',str(receipt),'--source-repo',str(repo),'--source-commit',commit,'--source','scripts/t2715/source/'+src+'='+str(root/'scripts/t2715/source'/src)]
 for h in ['workflow.h','va_range.h']:
  wrapper+=['--header','scripts/t2715/source/'+h+'='+str(root/'scripts/t2715/source'/h)]
 with (out/(obj.stem+'-compile.log')).open('w') as log:
  subprocess.run(wrapper+['--',*cmd],stdout=log,stderr=subprocess.STDOUT,check=True)
 shutil.copy2(obj,out/obj.name);objects.append(dict(path='out/t2715/'+obj.name,sha256=sha(out/obj.name),receipt=receipt.name))
for name in ['test_va','test_workflow']:
 exe=build/name
 subprocess.run(['g++','-std=c++17','-Wall','-Wextra',str(root/'scripts/t2715/source'/f'{name}.cpp'),'-o',str(exe)],check=True)
 args=[str(exe)]
 if name=="test_workflow":args.append(tempfile.mkdtemp(prefix="workflow-",dir=build))
 subprocess.run(args,cwd=build,check=True)
base=repo/'out/t2602/driver/lib/libouncevk.a'
recipe=dict(task='T2715',source_commit=commit,objects=objects,tests=['VA boundaries/overflow PASS','inherited sonda132 journal/marker/display injected failures PASS'],entry='main (standalone only; replace main and probe132 objects, never add both mains)',control=dict(path=str(base),sha256=sha(base),driver_commit='68c926c2a31b6cf05e7c10df814d878ef84247cf'),link='E2 composes standalone NRO using full archive path and existing sonda132 inherited harness dependencies; preserve link map; no R0 or T2712 modification',marker='sdmc:/switch/me1-drv0.cfg exact bytes 31 0a; absent/invalid => OFF; interactive opt-in separately: sdmc:/switch/me1-drv0-interactive.cfg exact 31 0a',output='sdmc:/switch/drv0-start-<tick>.log; sdmc:/switch/drv0/run-<tick>.log; watchdog: sdmc:/switch/drv0-timeout-<tick>.log',deadline='50s watchdog exits process on stalled driver/cleanup; 5s fence; automatic default exits after persisted result + one visible frame; interactive cfg opts into held screen',limits=['No physical execution; compatibility NOT_DECLARED','Small 1MiB aligned import only; full 3758096384-byte arena NOT tested','Sampled VA/BDA/map ranges only, global reservation MUST be inspected in each linked driver','Inherited NRO objects conserved by hash only: E2 must enumerate; no global provenance PASS','Watchdog process exit on driver stall cannot guarantee visible result; durable SD timeout attempted'],candidate_sdk='NOT_LOCATED; see package-origin.json; compose V1 control now, same objects for candidate when supplied')
(out/'composition.json').write_text(json.dumps(recipe,indent=2)+'\n')
print(json.dumps(recipe,indent=2))
