import json,pathlib,hashlib,shutil
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');P=R/'out/135-cached-upload-prepared';U=R/'out/cached-upload-on133';F=P/'frozen';F.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))
def path(s):return pathlib.Path(s) if s.startswith('/') else R/s
recipes=['compose-recipe.json','runtime-ui-recipe.json','overlay-recipe.json'];hashes={}
for n in recipes:
 b=(U/n).read_bytes();hashes[n]=hashlib.sha256(b).hexdigest();(F/n).write_bytes(b)
r=read(F/'compose-recipe.json');u=read(F/'runtime-ui-recipe.json');assert r['ready'] and r['task'].startswith('T1698') and not r['profiler'];assert u['ready'];assert hashes['overlay-recipe.json']==u['overlay_recipe_sha256']
issues=[];objs=[]
for o in u['objects']+r['objects']:
 obj=path(o['path']);recpath=path(o['receipt']);rec=read(recpath);assert sha(obj)==o['sha256']==rec['object']['sha256']
 if 'receipt_sha256' in o:assert sha(recpath)==o['receipt_sha256']
 if 'receipt_digest_sha256' in o:assert rec['receipt_digest_sha256']==o['receipt_digest_sha256']
 dest=F/(o['member']+'.receipt.json');shutil.copyfile(recpath,dest);shutil.copyfile(obj,F/o['member'])
 for x in rec['sources']+rec['headers']:
  pp=pathlib.Path(x['local_path'])
  if not pp.exists():issues.append({'member':o['member'],'path':str(pp),'issue':'MISSING'})
  elif sha(pp)!=x['sha256_before']:issues.append({'member':o['member'],'path':str(pp),'issue':'HASH_MISMATCH'})
 objs.append(dict(member=o['member'],path=str(F/o['member']),sha256=o['sha256'],receipt=str(dest),receipt_sha256=sha(dest),original=o))
(P/'frozen-inputs.json').write_text(json.dumps(dict(recipes=hashes,objects=objs,issues=issues),indent=2)+'\n');print('Frozen recipes and',len(objs),'objects; source/header issues',len(issues));print(json.dumps(issues[:8],indent=2));assert not issues
