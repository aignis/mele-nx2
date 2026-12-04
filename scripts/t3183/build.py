"""Rebuild only the two unchanged-source consumers of Snapshots storage."""
from pathlib import Path
import subprocess,sys,json,tarfile,io,shutil
R=Path('/mnt/v/masseffect/me1-sw2');g=['git','--git-dir='+str(R/'.git')];c=subprocess.check_output(g+['rev-parse',sys.argv[1]],text=True).strip();remote=subprocess.check_output(g+['ls-remote','origin','refs/heads/e1/t3183-stable-consumers'],text=True).strip();assert remote.split()[0]==c
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
B=Path('/tmp/me1-build/t3183-switch');S=B/'source';O=R/'out/t3183-build';S.mkdir(parents=True,exist_ok=True);O.mkdir(exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive',c,'renderer/base133','runtime/switch/source','scripts/t1987','scripts/t2538'])))as t:t.extractall(S,filter='data')
for path in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=S/'header-overlay'/path;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S/'renderer/base133/base'/path,p)
replay=json.loads((R/'out/t1958-rebuild/replay-plan.json').read_text());templates={}
names=['src__video_core__buffer_cache__buffer.cpp.o','src__video_core__buffer_cache__buffer_cache.cpp.o','src__video_core__renderer_vulkan__vk_instance.cpp.o','src__video_core__renderer_vulkan__vk_shader_hle.cpp.o']
for name in names:
 p=R/'out/t2181-f2'/(name+'.receipt.json')
 if p.exists():d=json.loads(p.read_text());templates[name]=dict(source=d['sources'][0]['git_path'],control_source_commit=d['sources'][0]['commit'],command=d['command'])
 else:
  u=next(u for u in replay['units']if u['unit']==name);src=u['command'][u['command'].index('-c')+1].split('/final-src/')[1];templates[name]=dict(source=src,control_source_commit='dee06e78c1f1456bbf099e025a3da482cc36c7a0',command=u['command'])
units=[]
for name,template in templates.items():
 src=template['source'];assert subprocess.check_output(g+['show',c+':'+src])==subprocess.check_output(g+['show',template['control_source_commit']+':'+src]),'non-header source changed'
 cmd=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2181-f2/source',str(S)).replace('/tmp/me1-build/t1958/final-src',str(S))for x in template['command']]
 for flag,value in [('-c',str(S/src)),('-o',str(B/'objects'/name))]:cmd[cmd.index(flag)+1]=value
 if '-MF'in cmd:cmd[cmd.index('-MF')+1]=str(B/'objects'/(name+'.d'))
 else:cmd+=['-MD','-MF',str(B/'objects'/(name+'.d'))]
 units.append(dict(unit=name,command=cmd))
(O/'recipe.json').write_text(json.dumps(dict(task='T3183',source_repo=str(R),source_commit=c,remote=remote,units=units),indent=2));s=(S/'scripts/t2538/build.py').read_text().replace('out/t2538',str(O.relative_to(R))).replace('/tmp/me1-build/t2538',str(B));exec(compile(s,'targeted-build','exec'))
