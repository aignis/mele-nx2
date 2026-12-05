"""Freeze exact project headers used by the byte-identical OFF reproduction."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent; inc=H/'include';inc.mkdir(exist_ok=True)
s=Path('/tmp/me1-build/t1816/off.d').read_text().replace('\\\n',' ')
rows=[]
for token in dict.fromkeys(s.split()[1:]):
 p=Path(token)
 if p.suffix!='.h':continue
 record={'original_path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
 if '/runtime/' in str(p) or '/codex-imports/' in str(p):
  dest=inc/p.name; assert not dest.exists() or dest.read_bytes()==p.read_bytes();dest.write_bytes(p.read_bytes());record['git_path']='scripts/t1816/include/'+p.name
 rows.append(record)
(H/'header-binding.json').write_text(json.dumps(rows,indent=2)+'\n');print('HEADERS',len(rows),'PROJECT',sum('git_path' in x for x in rows))
