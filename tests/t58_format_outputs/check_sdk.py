from pathlib import Path
import subprocess,json,sys,importlib.util
r=Path(__file__).resolve().parents[2];d=r/'tests/t58_format_outputs';o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False)
spec=importlib.util.spec_from_file_location('t58_prepare',d/'prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
s=p.generate((r/'runtime/bare/libc_shims.c').read_text(),r/'runtime/host/host_libc_patch.sed',helpers=False);s=s.replace('host_sh_call','nro_sh_call').replace('cntvct_el0','cntpct_el0').lstrip('\ufeff');s=subprocess.run(['sed','-f',str(r/'runtime/host/host_io_patch.sed')],input=s,capture_output=True,text=True,check=True).stdout;(o/'sw_libc_shims.c').write_text('#define ME1_HOST_ROOT "sdmc:/me1/ME1/"\n'+s)
(o/'sw_libm_shims.c').write_text(p.math_source((r/'runtime/bare/libm_shims.c').read_text()))
rows=[]
for mode,extra in [('cooperative',[]),('native2',['-DLIFT_NATIVE_2CORE','-DLIFT_GUEST_STORE_LEASE']),('cpu-only',['-DLIFT_NATIVE_2CORE','-DLIFT_GUEST_STORE_LEASE','-DLIFT_GUEST_STORE_CPU_ONLY'])]:
 for name,source in [('libc',o/'sw_libc_shims.c'),('math',o/'sw_libm_shims.c'),('fast',r/'runtime/switch/source/lift_fast_libc.c'),('dispatch',r/'runtime/switch/source/lift_dispatch.c')]:
  obj=o/(mode+'-'+name+'.o');cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-O2','-g','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-ffunction-sections','-fshort-wchar','-fstack-usage','-w','-D__SWITCH__','-DME1_NRO_FILELIST','-DLIFT_SYNC_CHECKS','-DLIFT_VIDEOCORE','-DLIFT_GFX=1','-I/opt/devkitpro/libnx/include','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e1-t40-game/artifacts/out/codex-imports/final',*extra,'-c',str(source),'-o',str(obj)]
  q=subprocess.run(cmd,capture_output=True,text=True);(o/(mode+'-'+name+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(mode=mode,source=name,command=cmd,rc=q.returncode));(o/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');print(mode,name,q.returncode,flush=True);assert not q.returncode,q.stderr
  q=subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-u',str(obj)],capture_output=True,text=True,check=True);(o/(mode+'-'+name+'-undefined.txt')).write_text(q.stdout);assert ('lift_vc_memory_write_acquire' in q.stdout)==(mode=='native2');assert ('lift_vc_memory_write_release' in q.stdout)==(mode=='native2')
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(o/'writers-sdk.a'),*map(str,o.glob('*.o'))],check=True)
subprocess.run(['python3','-B',str(r/'scripts/t8b_audit_switch_tls.py'),str(o/'writers-sdk.a'),str(o/'isa.json'),'--require-clean'],check=True)
