import json,hashlib
from pathlib import Path
root=Path('/mnt/v/masseffect/me1-sw2')
def read(p):return json.loads(p.read_text())
r=root/'out/128b-on133-driver-profile-prepared'
v=read(r/'verification.json'); b=(root/v['artifacts']['receipt']['path']).read_bytes()
assert hashlib.sha256(b).hexdigest()==v['artifacts']['receipt']['sha256']
c=json.loads(b);a=read(root/'out/128d-crash-ab-prepared/B/composition-recipe.json')
for k,ref in [('runtime_control','runtime'),('corpus_control','corpus_hashes'),('archives_control','effective_archives')]:
 assert a[k]==c[ref],k
out=root/'out/128d-crash-ab-prepared/B/isa-evidence/control-binding.json'
out.write_text(json.dumps({'status':'PASS','receipt_sha256':hashlib.sha256(b).hexdigest(),'runtime':66,'corpus':466,'archives':14,'comparison':'composition control hashes equal immutable audited-control receipt'},indent=2)+'\n')
print('Control receipt binding PASS')
