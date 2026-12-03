from pathlib import Path
import json,tarfile,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/t2611');D=Path('/mnt/v/masseffect/me1-sw2/out/t2609');paths={}
for f in D.glob('*.dependencies.json'):paths.update(json.loads(f.read_text()))
rows=[];missing=[]
with tarfile.open(O/'t2609-external-dependencies.tar.gz','w:gz') as t:
 for p,h in sorted(paths.items()):
  if p.startswith('/tmp/me1-build/t2609/source/') or p.startswith('/opt/'):continue
  q=Path(p)
  if not q.is_file():missing.append(p);continue
  a=hashlib.sha256(q.read_bytes()).hexdigest();assert a==h,p;t.add(q,arcname=p.lstrip('/'),recursive=False);rows.append(dict(path=p,sha256=a))
(O/'persistent-dependencies.json').write_text(json.dumps(dict(preserved=rows,missing=missing,toolchain='Persistent /opt/devkitpro; identity retained in compile receipts. Frozen source regenerated from Git into out/t2611/work/source.'),indent=2)+'\n');print('external preserved',len(rows),'missing',len(missing))
