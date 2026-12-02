import pathlib,subprocess,io,tarfile,json,shutil
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2174-id-buckets');O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','scripts/t2040','scripts/t2154','scripts/t2174','scripts/t1987']))) as t:t.extractall(O/'source',filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h']:
 p=O/'source/header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'source/renderer/base133/base'/gp,p)
r=json.loads(pathlib.Path('V:/masseffect/me1-sw2/out/t2154-bucket-entry/recipe.json').read_text())
r=json.loads(json.dumps(r).replace('/out/t2154-bucket-entry','/out/t2174-id-buckets').replace('/tmp/me1-build/t2154','/tmp/me1-build/t2174'))
r.update(task='T2174',source_commit=commit,base_commit='7b41b14e0767d0cb3dc7c9b8eab44c41642ceab2')
(O/'recipe.json').write_text(json.dumps(r,indent=2));print(commit)
