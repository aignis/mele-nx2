"""Freeze committed T2154 and reuse the six coherent T2149 compiler recipes."""
import io,json,pathlib,subprocess,tarfile,shutil
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2154-bucket-entry');O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','scripts/t2040','scripts/t2154','scripts/t1987']))) as t:t.extractall(O/'source',filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h']:
    p=O/'source/header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'source/renderer/base133/base'/gp,p)
old=pathlib.Path('V:/masseffect/me1-sw2/out/t2149-5219-walk')
recipe=json.loads((old/'recipe.json').read_text());repaired={u['unit']:u for u in json.loads((old/'resume-recipe.json').read_text())['units']}
for i,u in enumerate(recipe['units']):
    u=repaired.get(u['unit'],u)
    u=json.loads(json.dumps(u).replace('/out/t2149-5219-walk','/out/t2154-bucket-entry').replace('/tmp/me1-build/t2149','/tmp/me1-build/t2154'))
    recipe['units'][i]=u
recipe.update(task='T2154',source_commit=commit,base_commit='bdd0f4f74031fc90d932cf3b843fc5c7c1b6573f')
(O/'recipe.json').write_text(json.dumps(recipe,indent=2));print(commit)
