from pathlib import Path
import subprocess,json,sys,hashlib
p=Path(__file__).resolve().parents[2];s=p/'runtime/switch/source';out=Path(sys.argv[1]);out.mkdir(exist_ok=False);commands=[]
pre='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';objs=[]
def run(cmd,label):
 cmd=list(map(str,cmd));r=subprocess.run(cmd,capture_output=True,text=True);(out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(cmd=cmd,rc=r.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2));print(label,r.returncode,flush=True);assert not r.returncode,r.stderr[-2000:]
flags=['-O2','-g','-std=gnu11','-fshort-wchar','-ffunction-sections','-fdata-sections','-fPIE','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-D__SWITCH__','-DLIFT_NATIVE_1CORE','-I/opt/devkitpro/libounce/include','-I'+str(s),'-I'+str(p/'runtime/bare')]
for checks in [False,True]:
 obj=out/('threads-'+('on' if checks else 'off')+'.o');run([pre+'gcc',*flags,*(['-DLIFT_SYNC_CHECKS'] if checks else []),'-c',s/'lift_threads.c','-o',obj],obj.stem);objs.append(obj)
 obj=out/('sync-'+('on' if checks else 'off')+'.o');run([pre+'gcc',*flags,*(['-DLIFT_SYNC_CHECKS'] if checks else []),'-c',s/'lift_sync.c','-o',obj],obj.stem);objs.append(obj)
(out/'readtp.o').write_bytes(subprocess.check_output([pre+'ar','p','/opt/devkitpro/libounce/lib/libounce.a','readtp.o']));objs.append(out/'readtp.o')
run([pre+'ar','rcs',out/'b6.a',*objs],'archive');run(['python3',p/'scripts/t8b_audit_switch_tls.py',out/'b6.a',out/'isa.json','--require-clean'],'isa')
(out/'hashes.json').write_text(json.dumps({str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in objs},indent=2))
# Preserve complete machine code for independent verification of key hot paths.
run([pre+'objdump','-dr',out/'threads-off.o'],'disassembly')
