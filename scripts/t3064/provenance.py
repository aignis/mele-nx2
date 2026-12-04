from pathlib import Path
import subprocess,hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3064';G=['git','--git-dir='+str(R/'.git')];C='776ba09263e87fe9b2020fac65304f424b6f0b2b';p=R/'out/t3059-build/backend.cpp.o';rec=Path(str(p)+'.receipt.json');r=json.loads(rec.read_text());entries=[]
assert hashlib.sha256(p.read_bytes()).hexdigest()=='be838be663b76165bed781defdf45ba4a95b58bd5f5ab3bad0404f32e6136d52'
for x in r['sources']+r['headers']:
 assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
 raw=subprocess.check_output(G+['show',C+':'+x['git_path']]);assert hashlib.sha256(raw).hexdigest()==x['git_blob_sha256'],x['git_path'];entries.append(dict(path=x['git_path'],sha256=x['git_blob_sha256'],compiled_commit=x['commit']))
(O/'provenance.json').write_text(json.dumps(dict(status='PASS_CHANGED_BACKEND_PARTIAL_DIAGNOSTIC',final_commit=C,object_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),receipt_sha256=hashlib.sha256(rec.read_bytes()).hexdigest(),entries=entries,scope='Generated producer receipt; source and headers match ported tree. Inherited objects conserved by hash only.'),indent=2));print('PASS backend generated receipt;',len(entries),'source/header blob entries match ported tree')
