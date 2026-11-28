from pathlib import Path
import json, shutil, subprocess
r=Path(__file__).resolve().parents[1];o=r/'out/t791-prepare';o.mkdir(exist_ok=True)
base=r/'out/t73/library';tree=o/'tree'
if not tree.exists():shutil.copytree(base/'tree',tree,symlinks=True)
for rel in ['video_core/cache_storage.cpp','video_core/renderer_vulkan/vk_pipeline_serialization.cpp']:
 shutil.copy2(r/'renderer/switch_videocore/nro32/src'/rel,tree/rel)
shutil.copy2(r/'renderer/switch_videocore/include/t791_prepare.h',tree/'t791_prepare.h')
objects=[]
for rel in ['video_core/cache_storage.cpp','video_core/renderer_vulkan/vk_pipeline_serialization.cpp']:
 name='src__'+rel.replace('/','__')+'.o'
 cmd=json.loads((base/(name+'.json')).read_text());cmd=[x.replace(str(base),str(o)) for x in cmd]
 (o/(name+'.json')).write_text(json.dumps(cmd))
 with (o/(name+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
 objects.append(str(o/name));print('SWITCH PASS',rel,flush=True)
lib=o/'libshadps4_videocore_sw2.a';shutil.copy2(base/lib.name,lib)
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';subprocess.run([ar,'r',str(lib)]+objects,check=True);subprocess.run([ar,'s',str(lib)],check=True)
pc=r/'out/t73/pc-current';mapping={}
for rel,cmd,cwd in json.loads((pc/'commands.json').read_text()):
 if rel not in ['video_core/cache_storage.cpp','video_core/renderer_vulkan/vk_pipeline_serialization.cpp']:continue
 cmd=list(cmd);cmd[1:1]=['-I'+str(tree)];cmd[cmd.index('-c')+1]=str(tree/rel)
 old=cmd[cmd.index('-o')+1];dest=o/('pc-'+Path(old).name);mapping[old]=str(dest)
 cmd[cmd.index('-o')+1]=str(dest);cmd[cmd.index('-MF')+1]=str(dest)+'.d'
 with dest.with_suffix('.log').open('w') as log:subprocess.run(cmd,cwd=cwd,stdout=log,stderr=log,check=True)
 print('PC PASS',rel,flush=True)
link=json.loads((pc/'link.json').read_text());link=[mapping.get(x,x) for x in link];link[link.index('-o')+1]=str(o/'replay')
with (o/'pc-link.log').open('w') as log:subprocess.run(link,cwd=json.loads((pc/"commands.json").read_text())[0][2],stdout=log,stderr=log,check=True)
print('PC LINK PASS',flush=True)
