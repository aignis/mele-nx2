from pathlib import Path
import json,subprocess,tarfile,io,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2191-f2a';W=R/'out/wt-e2-fixed';B=Path('/tmp/me1-build/t2191');(B/'objects').mkdir(parents=True,exist_ok=True)
s=json.loads((O/'source-selection.json').read_text());c=s['source_commit'];g=['git','--git-dir='+str(R/'.git')]
remote=subprocess.check_output(g+['ls-remote','origin','refs/heads/e2/t2191-f2a-sources'],text=True);assert remote.split()[0]==c
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive',c,'renderer/base133','runtime','scripts/t1987']))) as f:f.extractall(O/'source',filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=O/'source/header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'source/renderer/base133/base'/gp,p)
a=json.loads((W/'metadata/t2068/recipe.json').read_text());units=[]
for u in a['units']:
 cmd=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2068-f2','/mnt/v/masseffect/me1-sw2/out/t2191-f2a').replace('/tmp/me1-build/t2068','/tmp/me1-build/t2191') for x in u['command']]
 units.append(dict(unit=u['unit'],command=cmd))
(O/'recipe.json').write_text(json.dumps(dict(task='T2191',source_commit=c,source_repo=str(R),compile_remote=remote,units=units),indent=2)+'\n')
print('PREPARED',c,len(units))
