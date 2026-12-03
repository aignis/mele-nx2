"""Frozen targeted Switch build; never links or emits an NRO."""
from pathlib import Path
import sys,json,subprocess,tarfile,io,shutil,hashlib
C=sys.argv[1];G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];C=subprocess.check_output(G+['rev-parse',C],text=True).strip()
remote=subprocess.check_output(G+['ls-remote','origin','refs/heads/entrega/2798-gpu-copy-diag'],text=True).strip()
assert remote;subprocess.run(G+['merge-base','--is-ancestor',C,remote.split()[0]],check=True)
B=Path('/tmp/me1-build/t2798');R=B/'source';O=Path('/mnt/v/masseffect/me1-sw2/out/t2798');O.mkdir(parents=True,exist_ok=True);R.mkdir(parents=True,exist_ok=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3,p
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'renderer/base133','scripts/t1987','scripts/t2538','scripts/t2798','metadata/t2068/recipe.json']))) as t:t.extractall(R,filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h','video_core/renderer_vulkan/vk_scheduler.h']:
 p=R/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/'renderer/base133/base'/gp,p)
r=json.loads((R/'metadata/t2068/recipe.json').read_text());r['units']=[u for u in r['units'] if any(n in u['unit'] for n in ['vk_scheduler.cpp','texture_cache.cpp','buffer_cache.cpp'])]
# Tile manager uses the same include environment as texture_cache, with its own source/object.
u=json.loads(json.dumps(r['units'][-1]));u['unit']='src__video_core__texture_cache__tile_manager.cpp.o';u['command']=[x.replace('texture_cache.cpp','tile_manager.cpp') for x in u['command']];r['units'].append(u)
for u in r['units']:
 u['command']=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2068-f2/source',str(R)).replace('/tmp/me1-build/t2068',str(B)) for x in u['command']]
 for flag in ['-o','-MF']:Path(u['command'][u['command'].index(flag)+1]).parent.mkdir(parents=True,exist_ok=True)
r.update(task='T2798',source_commit=C,baseline='1322890a6d28708e1c55879b2825b3227c39711c',source_repo='/mnt/v/masseffect/me1-sw2',compile_remote=remote)
(O/'recipe.json').write_text(json.dumps(r,indent=2))
s=(R/'scripts/t2538/build.py').read_text().replace('out/t2538','out/t2798').replace('/tmp/me1-build/t2538','/tmp/me1-build/t2798')
exec(compile(s,'t2798-build','exec'))
# Test precisely the committed state machine used by the scheduler.
rows=[]
for name,flags in [('plain',[]),('asan-ubsan',['-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
 cmd=['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(R/'renderer/base133/layers/01'),*flags,str(R/'scripts/t2798/test.cpp'),'-o',str(B/name)]
 subprocess.run(cmd,check=True);subprocess.run([str(B/name)],check=True);rows.append(dict(case=name,status='PASS',command=cmd))
(O/'tests.json').write_text(json.dumps(dict(task='T2798',tests=rows),indent=2)+'\n')
shutil.copytree(R/'scripts/t2798',O/'source/scripts/t2798',dirs_exist_ok=True)
print('PASS targeted objects and ring association/recycling tests')
