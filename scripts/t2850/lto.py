"""Thor-only four-unit LTO codegen; fail closed on type conflicts.
Consumes the exact-source normal reconstruction gate. Never runs the target.
"""
from pathlib import Path
import hashlib,json,subprocess,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2850';T=Path('/home/icasula/me1-build/t2850');T.mkdir(parents=True,exist_ok=True);D=O/'thor';D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(j):(D/'receipt.json').write_text(json.dumps(j,indent=2)+'\n')
j=json.loads((O/'normal-reconstruction.json').read_text());assert j['status']=='NORMAL_FOUR_OBJECTS_EQUIVALENT_LTO_NOT_STARTED'
r=dict(task='T2850',platform='thor',status='LTO_PENDING',normal_gate_sha256=sha(O/'normal-reconstruction.json'),objects=[],roots=[],commands=[],limits=['Only these four units participate in LTO. No video_core.','No execution, measurement, NRO or Switch IR; inherited provenance remains partial.'])
def execute(cmd,log):
 r['commands'].append(cmd);p=subprocess.run(cmd,capture_output=True,cwd=T);(D/log).write_bytes(p.stdout+p.stderr);assert p.returncode==0,log+' failed (exit '+str(p.returncode)+')'
try:
 roots=set();objs=[]
 for row in j['rows']:
  old=json.loads(Path(row['original_receipt']).read_text())['object']['path']
  for line in subprocess.check_output(['aarch64-linux-gnu-nm','-g','--defined-only',old],text=True).splitlines():
   cols=line.split()
   if len(cols)==3:roots.add(cols[-1])
  cmd=[x.replace('/tmp/me1-build/t2850',str(T)) for x in row['command']];obj=T/(row['name']+'.lto.o');cmd[cmd.index('-o')+1]=str(obj);cmd+=['-flto','-fno-fat-lto-objects','-Werror=lto-type-mismatch']
  execute(cmd,row['name']+'.lto.log');sections=subprocess.check_output(['aarch64-linux-gnu-readelf','-SW',str(obj)],text=True);assert '.gnu.lto_' in sections
  r['objects'].append(dict(name=row['name'],path=str(obj),sha256=sha(obj),ir_sections=True,command=cmd));objs.append(str(obj))
 r['roots']=sorted(roots)
 # Force all global ABI/asm/callback entry points to survive the four-unit link.
 out=T/'hle-lto.o';cmd=['aarch64-linux-gnu-gcc','-r','-nostdlib','-O2','-flto','-flinker-output=nolto-rel','-Werror=lto-type-mismatch','-save-temps',*['-Wl,-u,'+s for s in sorted(roots)],*objs,'-o',str(out)]
 execute(cmd,'codegen.log');assert '.gnu.lto_' not in subprocess.check_output(['aarch64-linux-gnu-readelf','-SW',str(out)],text=True)
 defs={x.split()[-1] for x in subprocess.check_output(['aarch64-linux-gnu-nm','-g','--defined-only',str(out)],text=True).splitlines() if len(x.split())==3};assert roots<=defs,sorted(roots-defs)
 dest=D/'hle-lto.o';shutil.copyfile(out,dest);r.update(status='LTO_CODEGEN_PASS_FINAL_LINK_PENDING',native_object=str(dest),native_object_sha256=sha(dest),ltrans=[dict(path=str(p),sha256=sha(p)) for p in T.glob('*ltrans*.o')])
 assert r['ltrans'],'No LTRANS objects; cannot certify LTO codegen'
except Exception as exc:r.update(status='BLOCKED_LTO',error=str(exc));print(r['status'],str(exc),flush=True)
finally:save(r)
print(r['status'],flush=True)
