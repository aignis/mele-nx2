"""Pin F4 worker inputs and repeat the minimal cross-queue detector, not hosrun."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');W=Path.cwd();O=R/'out/t3522';F=O/'fixture';O.mkdir(exist_ok=True)
paths=['renderer/base133/layers/09/liverpool.cpp','renderer/base133/base/video_core/amdgpu/liverpool.h','scripts/t2004/worker_bank.py']
rows=[]
for p in paths:
 b=subprocess.check_output(['git','show','a4bee97:'+p]);f=F/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b);rows.append(dict(path=p,commit='a4bee97efd698fe5cb98cd54da61a262ca40d6dd',sha256=hashlib.sha256(b).hexdigest()))
# Keep tests separate from baseline fixture; no production edits or candidate compilation.
bank=subprocess.check_output(['git','show','51434ad6:scripts/t3519/cross_queue.py']).decode().replace('/tmp/me1-build/t3519/worker','/tmp/me1-build/t3522/worker')
bank=bank.replace('namespace T2736 {', 'namespace T3157 {enum {OnSubmit,Flush}; struct Scope {template<class...T>Scope(T...){} };} template<class...T>void lift_r0v3_admit(T...){} namespace T2736 {')
(O/'cross_queue.py').write_text(bank)
(O/'source-identity.json').write_text(json.dumps(rows,indent=2))
print('Pinned three exact F4 blobs; fixture ready')
