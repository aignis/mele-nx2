from pathlib import Path
import json,hashlib
D=Path('/mnt/v/masseffect/me1-sw2/out/t1205/switch');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((D/'receipt.json').read_text())
for name,e in r['files'].items():
 p=D/name;assert p.stat().st_size==e['bytes'] and sha(p)==e['sha256'],name
recipe=json.loads((D/'e2-recipe.json').read_text())
for name,e in recipe['inputs'].items():
 p=Path(e['path']);assert p.stat().st_size==e['bytes'] and sha(p)==e['sha256'],name
assert recipe['configuration']['hz']==100 and recipe['configuration']['depth']==512 and recipe['configuration']['records']==8192 and recipe['configuration']['default']=='OFF'
logs=list(D.glob('qemu-*.log'))+[p for p in D.glob('adapter-*.log') if '-build' not in p.name];assert len(logs)>=13
for p in logs:assert 'PASS' in p.read_text(),p.name
(D/'verification.log').write_text('PASS hashes, immutable utility inputs, QEMU/adapter evidence and coherent512/8192/100Hz defaultOFF recipe\n')
print('PASS',len(r['files']),'artifacts; physical Horizon remains pending')
