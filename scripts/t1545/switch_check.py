from pathlib import Path
import subprocess,json,hashlib,os
R=Path(__file__).resolve().parents[2];S=R/'runtime/switch/source';O=Path('/mnt/v/masseffect/me1-sw2/out/130-partial-stop');B=Path('/home/icasula/e2-t1545-tests/switch');B.mkdir(parents=True,exist_ok=True)
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';objcopy='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy'
flags=['-O2','-I/mnt/v/masseffect/me1-sw2/out/codex-imports/final','-Wall','-Wextra','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-ffunction-sections','-D__SWITCH__','-DME1_NRO_FILELIST','-DLIFT_STOP=0','-DLIFT_FAULT=0','-DLIFT_NAME=test130','-DLIFT_TRACE_FULL=0','-DLIFT_TRACE_RING=0','-DLIFT_NATIVE_2CORE','-DLIFT_SYNC_CHECKS','-DLIFT_T73_SIX_CORE','-DME1_AUDIO','-DLIFT_NOLOG','-DME1_FAST_HLE=1','-I'+str(S),'-I'+str(R/'runtime/bare'),'-I/opt/devkitpro/libnx/include','-I/home/icasula/e2-t1214-profiler/runtime/switch/profiler','-I'+str(R/'out/lift-gen'),'-I'+str(R/'out/codex-imports/final')]
commands=[];results={}
def run(cmd,name):
 commands.append([str(x) for x in cmd]);p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-3000:])
for src in ['lift_safe_dispatch.c','lift_threads.c','runtime_lift.c','lift_audio_sw2.c','lift_nro_io.c','lift_session.c','lift_dispatch.c','lift_terminal_record.c','lift_terminal_exit.c','lift_sync.c','partial-mode.c']:
 for mode in ['off','on']:
  obj=B/(src+'-'+mode+'.o');run([cc,*flags,*(['-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_TEST_ONLY=1','-DLIFT_SAFE_PARTIAL_MODE=1'] if mode=='on' else []),'-c',S/src,'-o',obj],src+'-'+mode)
  results[src+'-'+mode]=hashlib.sha256(obj.read_bytes()).hexdigest()
  if mode=='off' and not src.startswith(('lift_safe_','partial-mode')):
   # Compile exact base source with the same compiler/flags and compare stripped payload.
   base=B/('base-'+src);base.write_bytes(subprocess.check_output(['git','-C',str(R),'show','5ce95f6db:runtime/switch/source/'+src]));old=B/(src+'-base.o');run([cc,*flags,'-x','c','-c',base,'-o',old],src+'-base')
   for path in [old,obj]:run([objcopy,'--strip-all',path,str(path)+'.stripped'],path.name+'-strip')
   assert Path(str(old)+'.stripped').read_bytes()==Path(str(obj)+'.stripped').read_bytes(),src+' OFF differs'
   results[src+'-OFF-equivalent']=True
# Generate the actual Switch HLE using the existing Makefile recipe, for both sources.
make=(R/'runtime/switch/Makefile.runtime-lift').read_text().splitlines();i=next(i for i,x in enumerate(make) if x.startswith('sw_libc_shims.c:'))
recipe=make[i+1].strip().removeprefix('@')
recipe=recipe.replace('$(if $(filter 1,$(IO_HLE)),| sed -f $(ROOT)/runtime/host/host_io_patch.sed)','| sed -f $(ROOT)/runtime/host/host_io_patch.sed').replace('$(ROOT)',str(R))
base=B/'base-libc_shims.c';base.write_bytes(subprocess.check_output(['git','-C',str(R),'show','5ce95f6db:runtime/bare/libc_shims.c']))
for variant,input_path in [('base',base),('modified',R/'runtime/bare/libc_shims.c')]:
 generated=B/(variant+'-sw_libc_shims.c');cmd=recipe.replace('$<',str(input_path)).replace('$@',str(generated));run(['bash','-c',cmd],variant+'-hle-generate')
 for mode in (['off'] if variant=='base' else ['off','on']):
  obj=B/(variant+'-hle-'+mode+'.o');run([cc,*flags,*(['-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_TEST_ONLY=1','-DLIFT_SAFE_PARTIAL_MODE=1'] if mode=='on' else []),'-fno-strict-aliasing','-c',generated,'-o',obj],variant+'-hle-'+mode)
  run([objcopy,'--strip-all',obj,str(obj)+'.stripped'],variant+'-hle-'+mode+'-strip');results[variant+'-hle-'+mode]=hashlib.sha256(obj.read_bytes()).hexdigest()
assert (B/'base-hle-off.o.stripped').read_bytes()==(B/'modified-hle-off.o.stripped').read_bytes(),'HLE OFF differs'
results['generated-HLE-OFF-equivalent']=True
# Production partial runtime objects, no TEST_ONLY and no complete-session certificate.
P=O/'binary';P.mkdir(exist_ok=True)
prodflags=[f for f in flags if f!='-DLIFT_NAME=test130']+['-g','-DLIFT_NAME=130-bounded-dispatch','-DLIFT_GFX=1','-DLIFT_VIDEOCORE','-DLIFT_YIELD_QUOTA=4096','-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_PARTIAL_MODE=1']
units=['runtime_lift.c','lift_threads.c','lift_dispatch.c','lift_audio_sw2.c','lift_nro_io.c','lift_session.c','lift_sync.c','lift_terminal_record.c','lift_terminal_exit.c','lift_safe_dispatch.c','partial-mode.c','safe_dispatch_guest.S']
for src in units:
 run([cc,*prodflags,'-c',S/src,'-o',P/(Path(src).stem+'.o')],src+'-production-partial')
run([cc,*prodflags,'-fno-strict-aliasing','-c',B/'modified-sw_libc_shims.c','-o',P/'sw_libc_shims.o'],'hle-production-partial')
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',P/'libpartial-runtime.a',*[P/(Path(src).stem+'.o') for src in units],P/'sw_libc_shims.o'],'archive-production-partial')
results['production_partial_no_complete_certificate']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in P.glob('*') if p.is_file()}
(O/'switch-commands.json').write_text(json.dumps(commands,indent=2)+'\n');(O/'switch-results.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results))
