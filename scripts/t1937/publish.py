"""Publish compact evidence only; binaries, objects and full maps stay canonical in out/."""
from pathlib import Path
import hashlib,json,shutil,datetime
R=Path('V:/masseffect/me1-sw2');W=Path('V:/masseffect/wt-e1-native-compose');O=R/'out/t1937-thor-segv';D=W/'out/t1937-thor-segv';D.mkdir(parents=True,exist_ok=True)
files=[]
for p in sorted(O.rglob('*')):
 if p.is_file() and p.suffix in {'.json','.jsonl','.txt','.gz','.sh'}:
  rel=p.relative_to(O);q=D/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q);h=hashlib.sha256(p.read_bytes()).hexdigest();assert hashlib.sha256(q.read_bytes()).hexdigest()==h;files.append({'path':str(rel).replace('\\','/'),'bytes':p.stat().st_size,'sha256':h})
index={'task':'T1937','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':files,'scope':'Evidence only; ELF, objects, raw logs and maps remain outside Git at canonical out/t1937-thor-segv/'}
(O/'published-evidence.json').write_text(json.dumps(index,indent=2)+'\n');shutil.copyfile(O/'published-evidence.json',D/'published-evidence.json');(D/'.gitattributes').write_bytes(b'* -text\n');print('PUBLISHED',len(files),'verified files')
