#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,shutil,concurrent.futures,sys
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'scripts'))
from t662_eos_overlay import transform as eos
from t63_submit_overlay import transform as gate
def transform(s):return gate(eos(s))
base=Path('/home/icasula/e2-integration-me1/out/nro54-library');fallback=Path('/home/icasula/e3-t529-nro49-build');new=r/'out/t63/library';new.mkdir(parents=True,exist_ok=True);tree=new/'tree'
shutil.copytree(base/'tree',tree,symlinks=True,dirs_exist_ok=True,ignore=shutil.ignore_patterns('src'))
if not (tree/'src').exists():(tree/'src').symlink_to('.')
for d in ['nro32/src','include','diagnostics']:
 shutil.copytree(r/'renderer/switch_videocore'/d,tree,dirs_exist_ok=True)
for p in tree.glob('*.cpp'):
 p.write_text(p.read_text().replace('../../../runtime/switch/source/',str(r/'runtime/switch/source')+'/'))
shutil.copyfile(r/'runtime/switch/source/ouncevk_channel_tap.h',tree/'ouncevk_channel_tap.h')
p=tree/'video_core/amdgpu/liverpool.cpp';p.write_text(transform(p.read_text()))
names=['backend.cpp.o','src__video_core__buffer_cache__buffer.cpp.o','src__video_core__renderer_vulkan__vk_scheduler.cpp.o','src__video_core__renderer_vulkan__vk_rasterizer.cpp.o','src__video_core__amdgpu__liverpool.cpp.o','t8_diag_switches.cpp.o','src__video_core__renderer_vulkan__vk_master_semaphore.cpp.o']
def compile(n):
 f=base/(n+'.json')
 if not f.exists():f=fallback/(n+'.json')
 if not f.exists():f=fallback/'src__video_core__renderer_vulkan__vk_scheduler.cpp.o.json'
 c=json.loads(f.read_text());c=[x.replace(str(f.parent/'tree'),str(tree)).replace('/home/icasula/e2-integration-me1/runtime/switch/source',str(r/'runtime/switch/source')) for x in c]
 if n=='src__video_core__renderer_vulkan__vk_master_semaphore.cpp.o':c[c.index('-c')+1]=str(tree/'video_core/renderer_vulkan/vk_master_semaphore.cpp')
 if n=='t8_diag_switches.cpp.o':c[c.index('-c')+1]=str(tree/'t8_diag_switches.cpp')
 c[1:1]=['-DT577_ENABLE=1','-MD'];c[c.index('-MF')+1]=str(new/(n+'.d'));c[c.index('-o')+1]=str(new/n)
 (new/(n+'.json')).write_text(json.dumps(c,indent=2))
 with (new/(n+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=log,check=True)
 deps=(new/(n+'.d')).read_text();assert str(base/'tree') not in deps and str(fallback/'tree') not in deps
 print('COMPILED',n,flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(compile,names))
lib=new/'libshadps4_videocore_sw2.a';shutil.copyfile(base/lib.name,lib);ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
subprocess.run([ar,'r',str(lib),*[str(new/n) for n in names]],check=True);subprocess.run([ar,'s',str(lib)],check=True)
