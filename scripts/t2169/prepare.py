"""Freeze T2169 and the four real rasterizer consumers with coherent recipes."""
import io,json,pathlib,subprocess,tarfile,shutil
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2169-periodic-submit');O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','scripts/t2040','scripts/t2169','scripts/t1987']))) as t:t.extractall(O/'source',filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
    p=O/'source/header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'source/renderer/base133/base'/gp,p)
recipe=json.loads(pathlib.Path('V:/masseffect/me1-sw2/out/t2162-mapped-ranges/recipe.json').read_text())
recipe=json.loads(json.dumps(recipe).replace('/out/t2162-mapped-ranges','/out/t2169-periodic-submit').replace('/tmp/me1-build/t2162','/tmp/me1-build/t2169'))
recipe.update(task='T2169',base_commit=subprocess.check_output(['git','rev-parse','fe2ed5e6'],text=True).strip(),source_commit=commit)
(O/'recipe.json').write_text(json.dumps(recipe,indent=2))
up=subprocess.check_output(['wsl','-d','Ubuntu','--','git','-C','/home/icasula/e3-t5-f952-20261123/upstream','show','8a66adabf:src/video_core/renderer_vulkan/vk_rasterizer.cpp'])
(O/'upstream-rasterizer.cpp').write_bytes(up);print(commit)
