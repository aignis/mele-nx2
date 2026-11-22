"""Build only: dedicated PF/OF/ABI NRO, frozen emitted fixture, guarded link.
Run in WSL after sourcing /opt/devkitpro/devkita64.sh. Never transfers to SD.
"""
import argparse,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
import link_guard,cpu_abi
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--emitted',type=Path,required=True);p.add_argument('--linux',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
digest=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inputs=[root/x for x in ['runtime/switch/test/test_pfof_sd.c','runtime/switch/test/test_guest_context.c','runtime/switch/test/guest_context_probe.S','runtime/switch/test/directed_fp_entry.S','runtime/switch/test/fp_fibers/probe.c','runtime/switch/test/fp_fibers/caller.S','runtime/bare/guest_context.c','runtime/bare/guest_context.S','runtime/bare/guest_call.S','runtime/bare/dispatch_guest.S','runtime/bare/threads.S','runtime/switch/source/lift_threads.c','runtime/bare/guest_context.h','runtime/switch/Makefile.runtime-lift', 'scripts/build_pfof_sd.py','scripts/prepare_pfof_crossings.py']]
inputs.append(a.emitted.resolve())
for name in ['specs.json','image.bin','code_001.s','elf.s','emitted/code_001.s']:
 f=a.emitted.resolve().parent/name
 if f.exists():inputs.append(f)
before={str(f):digest(f) for f in inputs}
build_id='pfof-sd-'+hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest()[:16]
(out/'sources').mkdir()
for i,f in enumerate(inputs):shutil.copyfile(f,out/'sources'/(str(i)+'-'+f.name))
commands=[]
def run(args,name):
 args=list(map(str,args));commands.append(args)
 r=subprocess.run(args,cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 (out/(name+'.txt')).write_bytes(r.stdout)
 if r.returncode:raise RuntimeError((name,r.returncode,r.stdout.decode(errors='replace')[-3000:]))
 return r.stdout
sdk=Path('/opt/devkitpro');cc=sdk/'devkitA64/bin/aarch64-none-elf-gcc'
objects=['bare_guest_context','bare_guest_context_asm','lift_threads','sw_threads_asm','sw_trampoline','bare_guest_call','bare_dispatch_guest','lift_dispatch_support','lift_cpu_fault']
build=root/'runtime/switch'/('build-'+build_id);build.mkdir(exist_ok=False)
run(['make','-B','-C',build,'-f',root/'runtime/switch/Makefile.runtime-lift','TOPDIR='+str(root/'runtime/switch'),'DEPSDIR='+str(build),'GFX=1','GFX_TARGET='+build_id,'NORING=1','DEFINES=-DLIFT_NOLOG']+[x+'.o' for x in objects],'make')
(out/'objects').mkdir()
for o in objects:shutil.copyfile(build/(o+'.o'),out/'objects'/(o+'.o'))
flags=['-O2','-g','-D__SWITCH__','-DLIFT_NOLOG','-DLIFT_DIRECTED_BANK','-DLIFT_DIRECTED_OF','-DLIFT_EMITTED_CONTEXT_GATE','-DPFOF_BUILD_ID="'+build_id+'"','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-I'+str(sdk/'libounce/include'),'-I'+str(sdk/'libnx/include'),'-I'+str(root/'runtime/bare')]
sources=[('report',root/'runtime/switch/test/test_pfof_sd.c',[]),('probe_asm',root/'runtime/switch/test/guest_context_probe.S',[]),('fp',root/'runtime/switch/test/fp_fibers/probe.c',['-Dmain=fp_bank_main']),('fp_caller',root/'runtime/switch/test/fp_fibers/caller.S',[]),('fp_entry',root/'runtime/switch/test/directed_fp_entry.S',[]),('emitted',a.emitted.resolve(),[])]
for name,source,extra in sources:run([cc]+flags+extra+['-c',source,'-o',out/'objects'/(name+'.o')],'compile-'+name)
obj=[out/'objects'/(x+'.o') for x in objects+[s[0] for s in sources]]
(out/'corpus.rsp').write_text(str(out/'objects/emitted.o')+'\n')
cpu_abi.require([out/'objects/emitted.o',out/'objects/bare_guest_context.o'])
command=[str(cc),'-specs='+str(sdk/'libnx/switch.specs')]+flags+['-Wl,-Map,'+str(out/'probe.map')]+list(map(str,obj))+['-L'+str(sdk/'libounce/lib'),'-L'+str(sdk/'libnx/lib'),'-L'+str(sdk/'portlibs/switch2/lib'),'-lkaihen','-lnx','-o',str(out/'probe.elf')]
run(command,'plan-link');shutil.copyfile(out/'probe.map',out/'plan.map')
snap=link_guard.snapshot(out/'plan.map',out/'corpus.rsp',out)
(out/'policy.json').write_text(json.dumps({'files':{k:v['sha256'] for k,v in snap['files'].items()},'members':snap['members'],'cpu_abi':cpu_abi.ABI_ID.decode()}))
run([sys.executable,root/'scripts/link_guard.py','--plan-map',out/'plan.map','--map',out/'probe.map','--rsp',out/'corpus.rsp','--policy',out/'policy.json','--manifest',out/'linked-manifest.json','--elf',out/'probe.elf','--']+command,'guarded-link')
symbols=run([sdk/'devkitA64/bin/aarch64-none-elf-nm',out/'probe.elf'],'symbols')
assert b' consoleInit' not in symbols
if b' __arm_tpidr2_save' in symbols:run([sys.executable,root/'scripts/patch_replay_libgcc.py',out/'probe.elf',out/'probe-patched.elf'],'patch-libgcc')
else:shutil.copyfile(out/'probe.elf',out/'probe-patched.elf')
run(['nacptool','--create','ME1 PF OF ABI SD','me1-sw2',build_id[-16:],out/'probe.nacp'],'nacp')
(out/'sdmc/switch').mkdir(parents=True)
nro=out/'sdmc/switch'/('ME1-PFOF-ABI-SD-'+build_id[-16:]+'.nro')
run(['elf2nro',out/'probe-patched.elf',nro,'--nacp='+str(out/'probe.nacp')],'elf2nro')
run([sys.executable,root/'scripts/check_nro.py',nro,out/'probe-patched.elf'],'nro-static')
run([sys.executable,root/'scripts/check_guest_accessor_static.py','--linux',a.linux.resolve(),'--switch',out/'probe-patched.elf','--out',out/'accessor-static.json'],'accessor-static')
assert before=={str(f):digest(f) for f in inputs},'sources changed during build'
report={'build_id':build_id,'status':'PREPARED_NOT_HORIZON_TESTED','nro':str(nro),'nro_sha256':digest(nro),'inputs':before,'linux_reference':{'path':str(a.linux.resolve()),'sha256':digest(a.linux)},'commands':commands,'artifacts':{str(f.relative_to(out)):digest(f) for f in out.rglob('*') if f.is_file()},'pending':['independent review','Horizon','cycles separate'],'transferred':False}
(out/'build-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
print(build_id,digest(nro),nro)
