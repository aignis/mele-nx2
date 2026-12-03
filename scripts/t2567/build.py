"""Freeze only new backend source; reuse T2538 compiler recipe and wrapper."""
from pathlib import Path
import json,subprocess,tarfile,io,sys
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2567');B=Path('/tmp/me1-build/t2567');R=B/'source';O.mkdir(exist_ok=True);R.mkdir(parents=True,exist_ok=True)
c=subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','rev-parse','e2/t2567-submit-counters'],text=True).strip()
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','archive',c,'renderer/base133','scripts/t1987','scripts/t2004/worker_bank.py','scripts/t2512','scripts/t2538'])))as t:t.extractall(R,filter='data')
import shutil
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=R/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/'renderer/base133/base'/gp,p)
r=json.loads((W/'metadata/tasks/T2538/recipe.json').read_text());r['task']='T2567';r['source_commit']=c;r['units']=[u for u in r['units']if u['unit']=='backend.cpp.o']
for u in r['units']:
 u['command']=[x.replace('/tmp/me1-build/t2538','/tmp/me1-build/t2567')for x in u['command']]
 for flag in ['-o','-MF']:Path(u['command'][u['command'].index(flag)+1]).parent.mkdir(parents=True,exist_ok=True)
(O/'recipe.json').write_text(json.dumps(r,indent=2))
s=(W/'scripts/t2538/build.py').read_text().replace('out/t2538','out/t2567').replace('/tmp/me1-build/t2538','/tmp/me1-build/t2567');exec(compile(s,str(W/'scripts/t2538/build.py'),'exec'),{'__file__':str(W/'scripts/t2538/build.py')})
