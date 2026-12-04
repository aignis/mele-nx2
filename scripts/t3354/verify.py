"""Compare a replay delivery to its original files by bytes, retaining evidence."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('replay',type=Path);a=p.parse_args()
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=load(a.reference/'delivery.json');new=load(a.replay/'delivery.json');rows=[]
for before,after in zip(old['files'],new['files'],strict=True):
 b=Path(before['path']);n=Path(after['path']);bh=sha(b);nh=sha(n)
 assert bh==before['sha256']and nh==after['sha256']
 same=bh==nh
 rows.append(dict(reference=str(b),replay=str(n),reference_sha256=bh,replay_sha256=nh,byte_identical=same))
 # A map necessarily records the new output path; code/data outputs must be identical.
 if b.suffix!='.map':assert same,(b,n)
x=load(a.replay/'equivalence.json');x['outputs']=rows;x['ELF_and_NRO_byte_identical']=True
(a.replay/'equivalence.json').write_text(json.dumps(x,indent=2))
print(json.dumps(dict(status='PASS',ELF_and_NRO_byte_identical=True,archive_copy_bytes_avoided=x['archive_copy_bytes_avoided'],elapsed_seconds=x['elapsed_seconds']),indent=2))
