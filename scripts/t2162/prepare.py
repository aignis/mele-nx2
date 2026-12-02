"""Freeze exact #5796 cut and four consumers with coherent F2 includes."""
import io,json,pathlib,subprocess,tarfile,shutil
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2162-mapped-ranges');O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','scripts/t2040','scripts/t2162','scripts/t1987']))) as t:t.extractall(O/'source',filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
    p=O/'source/header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'source/renderer/base133/base'/gp,p)
old='/mnt/v/masseffect/me1-sw2/out/t2142-f2/source';new='/mnt/v/masseffect/me1-sw2/out/t2162-mapped-ranges/source'
prefix=json.loads(pathlib.Path('V:/masseffect/me1-sw2/out/t2142-f2/recipe.json').read_text())['units'][0]['command'];includes=[]
for a in prefix:
    if a.startswith('-I'+old) and a.replace(old,new) not in includes:includes.append(a.replace(old,new))
recipe=json.loads(pathlib.Path('V:/masseffect/me1-sw2/out/t2149-5219-walk/recipe.json').read_text())
scan="from pathlib import Path;import json;d=Path('/tmp/me1-build/t1958/final-renderer');print(json.dumps([p.name[:-2] for p in d.glob('*.d') if 'video_core/renderer_vulkan/vk_rasterizer.h' in p.read_text()]))"
consumers=json.loads(subprocess.check_output(['wsl','-d','Ubuntu','--','python3','-c',scan],text=True));units=[]
for u in recipe['units']:
    if u['unit'] not in consumers:continue
    u=json.loads(json.dumps(u).replace('/out/t2149-5219-walk','/out/t2162-mapped-ranges').replace('/tmp/me1-build/t2149','/tmp/me1-build/t2162'))
    u['command'][1:1]=includes
    u['command']=[new+'/renderer/base133/layers/02/t8_guest_memory.h' if a=='/home/icasula/e2-t72-all-in-one/out/t72/library/tree/t8_guest_memory.h' else a for a in u['command']]
    units.append(u)
assert len(units)==len(consumers)==4
recipe.update(task='T2162',base_commit=subprocess.check_output(['git','rev-parse','729a4a71'],text=True).strip(),source_commit=commit,units=units,consumer_depfiles=consumers)
(O/'recipe.json').write_text(json.dumps(recipe,indent=2));print(commit)
