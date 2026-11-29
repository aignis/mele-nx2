"""Build effective destination shader compiler for the PC host; no renderer sources compiled."""
from pathlib import Path
import concurrent.futures,json,subprocess,sys,shutil,hashlib
r=Path(__file__).resolve().parents[2];tree=Path(sys.argv[1]);o=Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=False)
assert shutil.disk_usage('/mnt/c').free>=20_000_000_000
(o/'portable_arch.h').write_text('#include '+chr(34)+'common/arch.h'+chr(34)+chr(10)+'#undef ARCH_X86_64'+chr(10))
jobs=[]
for name,cmd,cwd in json.loads((r/'out/t73/pc-current/commands.json').read_text()):
 if not name.startswith('shader_recompiler/'):continue
 cmd=list(cmd);cmd[1:1]=['-ftrivial-auto-var-init=zero','-D__SWITCH__','-I'+str(tree),'-include',str(tree/'t8_guest_memory.h'),'-ffunction-sections','-fdata-sections']
 src=tree/name;dest=o/(name.replace('/','__')+'.o')
 cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(dest);cmd[cmd.index('-MF')+1]=str(dest.with_suffix('.d'))
 if name=='shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp':cmd[1:1]=['-include',str(o/'portable_arch.h')]
 jobs.append((name,cmd,cwd))
def run(job):
 name,cmd,cwd=job;dest=Path(cmd[cmd.index('-o')+1]);log=dest.with_suffix('.log')
 with log.open('w') as f:p=subprocess.run(cmd,cwd=cwd,stdout=f,stderr=subprocess.STDOUT)
 if p.returncode:print('FAILED',name,log.read_text()[-1500:],flush=True)
 return name,p.returncode
(o/'commands.json').write_text(json.dumps(jobs,indent=2))
with concurrent.futures.ThreadPoolExecutor(2) as pool:results=list(pool.map(run,jobs))
(o/'results.json').write_text(json.dumps(results,indent=2));assert not any(rc for _,rc in results)
print('PASS',len(jobs),'native effective destination shader objects; existing PC objects untouched',flush=True)
