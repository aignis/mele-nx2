from pathlib import Path
import subprocess,json,sys,hashlib
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False);sys.path.insert(0,str(r/'tests/t51_fios_publication'));from prepare import generate
s=generate(r,(r/'runtime/bare/libc_shims.c').read_text());s=s[:s.index('\nint t51_try_fios_lock')];s=s.replace('host_sh_call','nro_sh_call').replace('cntvct_el0','cntpct_el0').lstrip('\ufeff')
s=subprocess.run(['sed','-f',str(r/'runtime/host/host_io_patch.sed')],input=s,capture_output=True,text=True,check=True).stdout
(o/'sw_libc_shims.c').write_text('#define ME1_HOST_ROOT "sdmc:/me1/ME1/"\n'+s)
rows=[]
for mode,extra in [('cooperative',[]),('native2',['-DLIFT_NATIVE_2CORE','-DLIFT_GUEST_STORE_LEASE']),('cpu-only',['-DLIFT_NATIVE_2CORE','-DLIFT_GUEST_STORE_LEASE','-DLIFT_GUEST_STORE_CPU_ONLY'])]:
 cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-O2','-g','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-ffunction-sections','-fshort-wchar','-fstack-usage','-w','-D__SWITCH__','-DME1_NRO_FILELIST','-DLIFT_SYNC_CHECKS','-I/opt/devkitpro/libnx/include','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),*extra,'-c',str(o/'sw_libc_shims.c'),'-o',str(o/(mode+'.o'))]
 q=subprocess.run(cmd,capture_output=True,text=True);(o/(mode+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(mode=mode,command=cmd,rc=q.returncode));(o/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');print(mode,q.returncode,flush=True);assert not q.returncode,q.stderr
 cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-u',str(o/(mode+'.o'))];q=subprocess.run(cmd,capture_output=True,text=True,check=True);(o/(mode+'-undefined.txt')).write_text(q.stdout)
 assert ('lift_vc_memory_write_acquire' in q.stdout)==(mode=='native2')
 assert ('malloc' in q.stdout)==(mode!='cooperative')
print('SDK ABI references PASS',flush=True)

cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(o/'libc-sdk.a'),*map(str,o.glob('*.o'))];subprocess.run(cmd,check=True)
subprocess.run(['python3','-B',str(r/'scripts/t8b_audit_switch_tls.py'),str(o/'libc-sdk.a'),str(o/'isa.json'),'--require-clean'],check=True)
