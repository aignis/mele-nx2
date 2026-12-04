"""Switch GCC15 four-unit IR and g++ LTO link; no NRO generation."""
from pathlib import Path
import hashlib,json,subprocess,shlex,shutil,os
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2850/switch';T=Path('/home/icasula/me1-build/t2850-switch');G='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
n=json.loads((O/'receipt.json').read_text());assert n['status']=='NORMAL_FOUR_EQUIVALENT'
base=R/'out/t2643';link=shlex.split((base/'run-link.sh').read_text().splitlines()[2]);selected=json.loads((base/'identity.json').read_text())['selected']['switch'];r=dict(task='T2850',status='LTO_PENDING',platform='switch',normal_gate_sha256=sha(O/'receipt.json'),objects=[],commands=[],limits=['Not executed or measured; no NRO.','Inherited provenance gaps remain; import_map.h reconstructed by equivalence without historical source hash.'])
def execute(cmd,log):
 r['commands'].append(cmd)
 with (O/log).open('w') as f:subprocess.run(cmd,check=True,cwd=T,stdout=f,stderr=subprocess.STDOUT,env=os.environ|{'DEVKITPRO':'/opt/devkitpro','DEVKITA64':'/opt/devkitpro/devkitA64'})
def defs(p):return {x.split()[-1] for x in subprocess.check_output([G+'nm','-g','--defined-only',str(p)],text=True).splitlines() if len(x.split())==3}
try:
 assert all(shutil.disk_usage(p).free>40e9 for p in ['/mnt/c','/mnt/v','/home/icasula'])
 for path,h in selected.items():assert sha(path)==h,path
 baseelf=base/'switch.elf';base_defs=defs(baseelf);roots=set();replacement={}
 for row in n['rows']:
  roots|=defs(row['original']) & base_defs
  obj=T/(row['name']+'.lto.o');cmd=list(row['normal_command']);cmd[cmd.index('-o')+1]=str(obj);cmd+=['-flto']
  execute(cmd,row['name']+'.lto.log');sections=subprocess.check_output([G+'readelf','-SW',str(obj)],text=True);assert '.gnu.lto_' in sections
  dest=O/'ir'/obj.name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(obj,dest);replacement[row['original']]=str(obj);r['objects'].append(dict(original=row['original'],path=str(dest),sha256=sha(dest),command=cmd))
 r['roots']=sorted(roots);(O/'roots.rsp').write_text('\n'.join('-Wl,--undefined='+s for s in sorted(roots))+'\n')
 cmd=[]
 for arg in link:
  if arg in replacement:arg=replacement[arg]
  if arg==str(baseelf):arg=str(T/'lto.elf')
  arg=arg.replace(str(base/'switch.map'),str(O/'lto.map'));cmd.append(arg)
 cmd+=['-O2','-flto','-Werror=lto-type-mismatch','@'+str(O/'roots.rsp'),'-save-temps=obj','-v']
 r.update(base_binary_sha256=sha(baseelf),selected=selected,link_command=cmd)
 execute(cmd,'link.log')
 loads={x[5:].strip() for x in (O/'lto.map').read_text().splitlines() if x.startswith('LOAD ')}
 assert all(p not in loads and replacement[p] in loads for p in replacement)
 for path,h in selected.items():
  assert sha(path)==h,path
  if path not in replacement:assert path in loads,path
 assert roots<=defs(T/'lto.elf'),sorted(roots-defs(T/'lto.elf'))
 codegen=list(T.glob('lto.elf*ltrans*.s'));assert codegen,'No LTRANS native assembly'
 log=(O/'link.log').read_text();assert '/15.2.0/lto1 ' in log and 'aarch64-none-elf/bin/as ' in log
 r['codegen']=[]
 for p in codegen:
  dest=O/'codegen'/p.name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(p,dest);r['codegen'].append(dict(path=str(dest),sha256=sha(dest)))
 dest=O/'switch.elf';shutil.copyfile(T/'lto.elf',dest);assert '.gnu.lto_' not in subprocess.check_output([G+'readelf','-SW',str(dest)],text=True)
 r.update(status='SWITCH_LTO_LINKED_NOT_RUN',binary=str(dest),binary_sha256=sha(dest),map_sha256=sha(O/'lto.map'))
except Exception as exc:r.update(status='BLOCKED_LTO',error=(str(exc.returncode)+' exit; see link/compile log' if isinstance(exc,subprocess.CalledProcessError) else str(exc)));print(r['status'],str(exc),flush=True)
finally:(O/'lto-receipt.json').write_text(json.dumps(r,indent=2)+'\n')
print(r['status'],flush=True)
