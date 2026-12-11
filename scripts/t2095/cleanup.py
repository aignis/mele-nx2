"""Preserve tested executable/depfiles, then remove only owned T2095 temporary objects."""
from pathlib import Path
import hashlib,json,shutil,datetime
W=Path('/tmp/me1-build/t2095').resolve();assert str(W)=='/tmp/me1-build/t2095' and not W.is_symlink();O=Path('/mnt/v/masseffect/me1-sw2/out/t2095-fetch-parser');r=json.loads((O/'recipe.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for u in r['units']:assert sha(W/'objects'/u['unit'])==sha(O/u['unit'])
shutil.copy2(W/'bank',O/'bank-host');D=O/'depfiles';D.mkdir(exist_ok=True)
for p in (W/'objects').glob('*.d'):shutil.copy2(p,D/p.name)
files=[p for p in W.rglob('*') if p.is_file() and (p.name.endswith(('.o','.o.d','.dependencies.txt')) or p.name=='dependencies.txt')]
assert files and all(p.resolve().is_relative_to(W) and not p.is_symlink() for p in files)
rows=[dict(path=str(p),size=p.stat().st_size,sha256=sha(p)) for p in files];record=dict(task='T2095',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),root=str(W),count=len(rows),bytes=sum(x['size'] for x in rows),files=rows,bank_host_sha256=sha(O/'bank-host'),preserved='13 canonical objects, native bank executable, depfiles, sources and receipts in out/t2095-fetch-parser')
for p in files:p.unlink()
(O/'cleanup.json').write_text(json.dumps(record,indent=2));print(json.dumps({k:record[k] for k in ['root','count','bytes']}))
