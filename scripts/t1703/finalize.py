from pathlib import Path
import json,hashlib,sys,datetime
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/cached-upload-on133');D=O/'t1703';P=Path('/mnt/v/masseffect/me1-sw2/out/135-cached-upload-prepared')
sys.path.insert(0,str(W/'scripts/t1690'));import compile_with_receipt as wrapper
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def resolve(s):
 p=Path(s);return p if p.is_absolute() else O.parents[1]/p
f=json.loads((P/'frozen-inputs.json').read_text());checks=[]
for row in f['objects']:
 backend=row['member']=='backend.cpp.o';obj=D/'backend.cpp.o' if backend else resolve(row['original']['path']);rp=D/'backend.cpp.o.receipt.json' if backend else resolve(row['original']['receipt']);r=json.loads(rp.read_text())
 assert r['receipt_digest_sha256']==wrapper.compute_receipt_digest(r)
 assert sha(obj)==r['object']['sha256']
 if not backend:assert sha(obj)==row['sha256'] and sha(rp)==row['receipt_sha256']
 for h in r['sources']+r['headers']:
  assert sha(h['local_path'])==h['sha256_before']==h['sha256_after']==h['git_blob_sha256'],h['local_path']
 checks.append(dict(member=row['member'],sha256=sha(obj),inputs=len(r['sources'])+len(r['headers']),status='PASS',unchanged=not backend))
assert len(checks)==7 and sum(x['unchanged'] for x in checks)==6
r=json.loads((D/'backend.cpp.o.receipt.json').read_text());old=json.loads((D/'compose-recipe.before.json').read_text());recipe=json.loads((O/'compose-recipe.json').read_text())
a=next(x for x in recipe['objects'] if x['member']=='backend.cpp.o');a.update(retained_from_t1695=False,path='out/cached-upload-on133/t1703/backend.cpp.o',sha256=r['object']['sha256'],bytes=(D/'backend.cpp.o').stat().st_size,source_commit=r['sources'][0]['commit'],receipt='out/cached-upload-on133/t1703/backend.cpp.o.receipt.json',header_count=len(r['headers']),duration_s=r['duration_s'],receipt_digest_sha256=r['receipt_digest_sha256'])
for name in ['backend.cpp.o','backend.cpp.o.receipt.json','backend.cpp.o.log']:
 recipe['files'][name]=dict(path='out/cached-upload-on133/t1703/'+name,bytes=(D/name).stat().st_size,sha256=sha(D/name))
recipe['ready']=True
# Other recipe metadata deliberately remains historical; only backend selection and file hashes change.
assert [x for x in recipe['objects'] if x['member']!='backend.cpp.o']==[x for x in old['objects'] if x['member']!='backend.cpp.o']
(D/'verification.json').write_text(json.dumps(dict(task='T1703 (cabeceras backend)',status='PASS_SOURCE_HEADER_PRECHECK',objects=checks,backend_commit=r['sources'][0]['commit'],backend_sha256=r['object']['sha256'],historical_backend_preserved=True,functional_changes=False,banks_repeated=False,global_provenance_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2)+'\n')
(O/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n');print('PASS: 7 objects, all receipt local inputs match; 6 objects and receipts unchanged; ready=true')
