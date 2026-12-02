"""Freeze committed sources and run the directed bank from Windows. No full link/NRO.
Usage: python scripts/t1967-runtime/prepare.py
"""
from pathlib import Path
import subprocess,hashlib,json,shutil,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/t1967/runtime-hook';O.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();base='4626c2106b6a83c9a83fff48d82fbe3fdd224ed4'
rows=[]
for src,name in [('runtime/bare/guest_call.S','guest_call.S'),('scripts/t1967-runtime/abi-bank.S','abi-bank.S')]:
 blob=subprocess.check_output(['git','show',commit+':'+src]);raw=Path(src).read_bytes();assert raw==blob,(src,'source/blob mismatch');(O/name).write_bytes(blob)
 rows.append(dict(path=src,commit=commit,source_sha256=sha(raw),blob_sha256=sha(blob),snapshot='out/t1967/runtime-hook/'+name))
original=subprocess.check_output(['git','show',base+':runtime/bare/guest_call.S']);(O/'original.S').write_bytes(original)
for p in Path(__file__).parent.glob('*.py'):shutil.copy2(p,O/p.name)
f=dict(task='T1967',source_commit=commit,base_commit=base,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources=rows,original_sha256=sha(original),disk={x:shutil.disk_usage(x+':/').free for x in ('C','V')})
(O/'frozen.json').write_text(json.dumps(f,indent=2)+'\n')
r=subprocess.run(['wsl','-d','Ubuntu','--','python3','/mnt/v/masseffect/me1-sw2/out/t1967/runtime-hook/run-bank.py']);raise SystemExit(r.returncode)
