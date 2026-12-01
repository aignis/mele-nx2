"""Read-only bank input gate. Does not compile, run unit tests, or mutate producers."""
import argparse, datetime, hashlib, json, pathlib, zipfile
p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);a=p.parse_args()
o=a.root/'out/profile-lifecycle-functional-bank';o.mkdir(parents=True,exist_ok=True)
b=a.root/'out/profile-lifecycle-fix';recipe=b/'compose-recipe.json'
files=['functional-bank-recipe.txt','t1662-checks.json','effective-sources.json','RECIPE-t1656.txt']
inputs=[]
for n in files:
 f=b/n
 inputs.append(dict(path=str(f),exists=f.exists(),sha256=hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else None))
result=dict(task='T1669',milestone=13,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='INPUT_MISSING' if not recipe.exists() else 'RECIPE_AVAILABLE_NEEDS_INSPECTION',required_recipe=str(recipe),inputs=inputs,compiled=False,switch_compiled=False,unit_tests_repeated=False,integrated_bank_run=False,physical_claims=False,coverage_pending=['effective source binding','T351 success through real sink','ARMED -> unique mark -> RUN -> COMPLETE','real session open/write/fsync/close/rename','authentic fatal before/after ready','owner retirement and genuine conflict','HUD real formatter with live state','final decoder and fatal non-publication'])
data=json.dumps(result,indent=2).encode()
with zipfile.ZipFile(o/'preflight.zip','w',zipfile.ZIP_DEFLATED) as z:
 z.writestr('preflight.json',data)
 for n in files:
  f=b/n
  if f.exists():z.write(f,'inputs/'+n)
z=o/'preflight.zip'
(o/'index.json').write_text(json.dumps(dict(task='T1669',milestone=13,status=result['status'],archive=z.name,sha256=hashlib.sha256(z.read_bytes()).hexdigest(),bytes=z.stat().st_size,scope='Read-only input gate; no integrated or physical PASS'),indent=2))
print(json.dumps(dict(status=result['status'],recipe_exists=recipe.exists(),index=str(o/'index.json'))))
