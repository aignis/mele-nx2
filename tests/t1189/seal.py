"""Seal preserved capture and code identities after commit; no device mutation."""
from pathlib import Path
import hashlib,json,shutil,subprocess
T=Path(__file__).resolve().parent;R=T.parents[1];W=Path('/mnt/v/masseffect/me1-sw2/out/t1189')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();branch=subprocess.check_output(['git','-C',str(R),'branch','--show-current'],text=True).strip();assert not subprocess.check_output(['git','-C',str(R),'status','--porcelain'],text=True).strip()
E=W/'provenance';E.mkdir(exist_ok=True)
for p in T.glob('*.py'):shutil.copyfile(p,E/p.name)
base=Path('/home/icasula/e2-t1178-hle-thor/out/t1178/build-case')
for src,dest in [(base/'control/link.map','link.map'),(base/'build.json','build.json'),(Path('/mnt/v/masseffect/me1-sw2/out/t993/p01A/attribution.json'),'t993-p01A-attribution.json'),(Path('/mnt/v/masseffect/me1-sw2/out/t1174/34ed75a7/reference84.json'),'reference84.json')]:shutil.copyfile(src,E/dest)
receipt=dict(task='T1189',description='attribution for next C++ batch',commit=commit,branch=branch,production_changed=False,emitter_changed=False,FTP=False,Switch=False,performance_comparison=False,scope='Two independent native ARM64 processes, 50s sampling each, strict diagnostic attribution; first15s kept but quiet35s crosscheck excludes known startup report overlap. Selected region self-only ceiling, no claimed game speedup.',artifacts={str(p.relative_to(W)):sha(p) for p in sorted(W.rglob('*')) if p.is_file() and p.name not in ['receipt.json','verification.log']})
(W/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('SEALED',commit,len(receipt['artifacts']))
