from pathlib import Path
import hashlib,json
O=Path(__file__).resolve().parent.parent
refs=json.loads((O.parent/'130-safe-dispatch/reference.json').read_text())['files'];proof=[]
for r in refs:
 p=Path(r['path']);h=hashlib.sha256(p.read_bytes()).hexdigest();assert h==r['sha256'],p
 proof.append(dict(path=str(p),sha256=h,bytes=p.stat().st_size))
for r in json.loads((O/'tests/off-equivalence.json').read_text()):
 p=O/'tests/off-generated'/r['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
(O/'tests/reference-proof.json').write_text(json.dumps(dict(status='PASS',safe_reference=proof,default_off_output_unchanged=True),indent=2))
print('Pinned 126/127 inputs and NRO/ELF intact;',len(proof),'files')
