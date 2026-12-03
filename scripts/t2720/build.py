"""Freeze an explicit T2720 commit; compile changed Switch units with receipts."""
from pathlib import Path
import sys, subprocess,json,tarfile,io,shutil
C=sys.argv[1];G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];C=subprocess.check_output(G+['rev-parse',C],text=True).strip()
remote=subprocess.check_output(G+['ls-remote','origin','refs/heads/entrega/2720-eop-gpu-timestamp'],text=True).strip()
assert remote, 'Delivery branch must be pushed before compilation'
subprocess.run(G+['merge-base','--is-ancestor',C,remote.split()[0]],check=True)
B=Path('/tmp/me1-build/t2720');R=B/'source';O=Path('/mnt/v/masseffect/me1-sw2/out/t2720');O.mkdir(parents=True,exist_ok=True);R.mkdir(parents=True,exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'renderer/base133','scripts/t1987','scripts/t2538','scripts/t2720','metadata/t2068/recipe.json','metadata/tasks/T2538/recipe.json']))) as t:t.extractall(R,filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h','video_core/renderer_vulkan/vk_scheduler.h','video_core/renderer_vulkan/t2720_eop_clock.h']:
 p=R/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/'renderer/base133/base'/gp,p)
r=json.loads((R/'metadata/tasks/T2538/recipe.json').read_text());r['units']=[u for u in r['units'] if 'liverpool' in u['unit']]
u=json.loads((R/'metadata/t2068/recipe.json').read_text())['units'][0]
u['command']=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2068-f2/source',str(R)).replace('/tmp/me1-build/t2068',str(B)) for x in u['command']]
r['units'].append(u)
for u in r['units']:
 u['command']=[x.replace('/tmp/me1-build/t2538',str(B)) for x in u['command']]
 for flag in ['-o','-MF']:Path(u['command'][u['command'].index(flag)+1]).parent.mkdir(parents=True,exist_ok=True)
r['changed']=['renderer/base133/layers/09/liverpool.cpp','renderer/base133/layers/10/vk_scheduler.cpp','renderer/base133/base/video_core/renderer_vulkan/vk_scheduler.h','renderer/base133/base/video_core/renderer_vulkan/t2720_eop_clock.h']
r.update(task='T2720',source_commit=C,baseline='1322890a',source_repo='/mnt/v/masseffect/me1-sw2',compile_remote=remote)
(O/'recipe.json').write_text(json.dumps(r,indent=2))
s=(R/'scripts/t2538/build.py').read_text().replace('out/t2538','out/t2720').replace('/tmp/me1-build/t2538','/tmp/me1-build/t2720')
exec(compile(s,'t2720-build','exec'))

subprocess.run([sys.executable,str(Path(__file__).with_name("correct_recipe.py")),"/mnt/v/masseffect/me1-sw2"],check=True)
