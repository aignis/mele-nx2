"""Diagnose the bank against frozen normal objects without rebuilding them."""
from pathlib import Path
import json,subprocess,hashlib,resource,fcntl
resource.setrlimit(resource.RLIMIT_CORE,(0,0));R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2856';B=Path('/home/icasula/me1-build/t2856');r=json.loads((O/'receipt.json').read_text());n=json.loads((R/'out/t2850/normal-reconstruction.json').read_text());objects=[json.loads(Path(x['original_receipt']).read_text())['object']['path'] for x in n['rows']];cmd=[]
for arg in r['commands'][0]:
 if arg==r['codegen']['path']:cmd+=objects
 elif arg==str(B/'runtime'):cmd.append(str(B/'control'))
 else:cmd.append(arg)
x=dict(task='T2856',scope='Same adapted full-runtime bank; exact retained normal objects, no normal recompilation',command=cmd,objects={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in objects})
with (O/'control-build.log').open('w') as f:p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
x['compile_returncode']=p.returncode
if p.returncode==0:
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);p=subprocess.run(['qemu-aarch64-static','-cpu','max',B/'control'],capture_output=True,timeout=240)
 (O/'control-qemu.log').write_bytes(p.stdout+p.stderr);x['qemu_returncode']=p.returncode
(O/'control.json').write_text(json.dumps(x,indent=2)+'\n');print({k:v for k,v in x.items() if 'returncode' in k},flush=True)
