"""Preserve boundary artifacts and remove only the owned temporary T2107 test outputs."""
from pathlib import Path
import hashlib,shutil,json,datetime
W=Path('/tmp/me1-build/t2107').resolve();assert str(W)=='/tmp/me1-build/t2107' and not W.is_symlink();O=Path('/mnt/v/masseffect/me1-sw2/out/t2107-sharp-fetch');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=list(W.iterdir());allowed={'boundary','boundary.o','parser-compatibility.o','tracking-control.o'};assert {p.name for p in files}==allowed
for p in files:
 assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(W)
 target=O/('boundary-host' if p.name=='boundary' else p.name)
 if target.exists():assert sha(p)==sha(target)
 else:shutil.copy2(p,target)
rows=[dict(path=str(p),size=p.stat().st_size,sha256=sha(p)) for p in files];record=dict(task='T2107',root=str(W),count=len(rows),bytes=sum(r['size'] for r in rows),files=rows,utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
for p in files:p.unlink()
(O/'cleanup.json').write_text(json.dumps(record,indent=2));print(json.dumps({k:record[k] for k in ['root','count','bytes']}))
