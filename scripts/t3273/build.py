"""Compile complete Switch backend from frozen delivery sources (no link)."""
from pathlib import Path
import subprocess,tarfile,io,json,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');G=['git','--git-dir='+str(R/'.git')];c=subprocess.check_output(G+['rev-parse','entrega/3273-present-publication'],text=True).strip();B=Path('/tmp/me1-build/t3273-switch');S=B/'source';S.mkdir(parents=True,exist_ok=True);O=R/'out/t3273/build';O.mkdir(exist_ok=True,parents=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',c,'renderer/base133','runtime/switch/source','scripts/t1987'])))as t:t.extractall(S,filter='data')
for p in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 d=S/'header-overlay'/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S/'renderer/base133/base'/p,d)
recipe=json.loads(subprocess.check_output(G+['show',c+':metadata/tasks/T2538/recipe.json']))
cmd=[v.replace('/tmp/me1-build/t2538',str(B))for v in recipe['units'][0]['command']]
for f,v in [('-c',str(S/'renderer/base133/layers/01/backend.cpp')),('-o',str(B/'backend.o')),('-MF',str(B/'backend.d'))]:cmd[cmd.index(f)+1]=v
for inc in [S/'runtime/switch/source',S/'renderer/base133/layers/00',S/'renderer/base133/layers/07',Path('/home/icasula/e3-t5-f952-20261123/upstream/src')]:cmd.insert(cmd.index('-c'),'-I'+str(inc))
(O/'command.json').write_text(json.dumps(dict(commit=c,command=cmd),indent=2))
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);print(p.stderr[-5000:]);assert p.returncode==0
shutil.copyfile(B/'backend.o',O/'backend.o');print('PASS complete Switch backend')
