"""Freeze guest bytes and CFG inputs; no objects can enter this pipeline."""
from pathlib import Path
import hashlib,json,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2213-f3-corpus';S=O/'inputs';S.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=json.loads((R/'out/t1967/receipt.json').read_text())
rows=[]
for row in old['rows']:
 p=Path(row['source']); assert p.suffix=='.s'
 q=S/p.name; assert not q.exists();shutil.copyfile(p,q)
 rows.append(dict(name=p.name,path=str(q),sha256=sha(q),source=str(p)))
assert len(rows)==466 and len({r['name'] for r in rows})==466
image=R/'out/wt-yield/out/lift/guest_image.bin'
(O/'input-manifest.json').write_text(json.dumps(dict(inputs=rows,image=dict(path=str(image),sha256=sha(image)),no_object_inputs=True),indent=2)+'\n')
print('INPUTS_FROZEN',len(rows))
