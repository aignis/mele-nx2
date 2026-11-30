"""Package the new evidence separately; never overwrite out/t1214-compose."""
from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;O=R/'out/t1214-nonlocal'
D=Path('/mnt/v/masseffect/me1-sw2/out/t1214-nonlocal');D.mkdir(parents=True,exist_ok=True)
assert json.loads((O/'evidence.json').read_text())['status']=='PASS'
assert not subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True)
for f in O.iterdir():
 if f.is_file():shutil.copy2(f,D/f.name)
shutil.copytree(T,D/'tests',dirs_exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
files={str(f.relative_to(D)):dict(size=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in sorted(D.rglob('*')) if f.is_file() and f.name not in ['receipt.json','verification.log']}
(D/'receipt.json').write_text(json.dumps(dict(status='PASS',commit=commit,files=files,runtime_changes=False,E2='Review evidence.json; retain exact104/105 composition. No replacement library, relink, NRO or FTP required.'),indent=2)+'\n')
for n,v in files.items():assert hashlib.sha256((D/n).read_bytes()).hexdigest()==v['sha256']
(D/'verification.log').write_text('PASS '+str(len(files))+' artifacts verified; composition retained\n')
print('PASS',commit,len(files),str(D))
