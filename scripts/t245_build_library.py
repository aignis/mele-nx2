#!/usr/bin/env python3
"""Compose independent exact19 library: immutable package plus stage variant import."""
import argparse,hashlib,json,subprocess,sys,shutil
from pathlib import Path
p=argparse.ArgumentParser()
for name in ['archive','commands','output']:p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args();r=Path(__file__).resolve().parents[1];a.output.mkdir(exist_ok=False);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
subprocess.run([sys.executable,str(r/'scripts/t235_build_library.py'),'--archive',str(a.archive),'--commands',str(a.commands),'--output',str(a.output/'storage')],check=True)
inc=a.output/'storage/include';shutil.copyfile(r/'renderer/switch_videocore/include/t245_shader_variant.h',inc/'t245_shader_variant.h');rows=json.loads(a.commands.read_text());c=next(x['command'].copy() for x in rows if x['name']=='src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o');source=c[c.index('-c')+1];patched=a.output/'pipeline_cache.cpp';subprocess.run([sys.executable,str(r/'scripts/t245_variant_overlay.py'),'--source',source,'--output',str(patched)],check=True)
c[1:1]=['-I'+str(inc)];c[c.index('-c')+1]=str(patched);obj=a.output/'src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o';c[c.index('-o')+1]=str(obj);assert not any('T235_PACKAGE_HOST_TEST' in x for x in c)
with (a.output/'compile.log').open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
lib=a.output/'libshadps4_videocore_sw2.a';shutil.copyfile(a.output/'storage/libshadps4_videocore_sw2.a',lib);ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';subprocess.run([ar,'r',str(lib),str(obj)],check=True);subprocess.run([ar,'s',str(lib)],check=True)
names=subprocess.check_output([ar,'t',str(a.archive)],text=True).splitlines();assert names==subprocess.check_output([ar,'t',str(lib)],text=True).splitlines();changed=[n for n in names if subprocess.check_output([ar,'p',str(a.archive),n])!=subprocess.check_output([ar,'p',str(lib),n])];assert set(changed)=={'src__video_core__cache_storage.cpp.o',obj.name}
(a.output/'manifest.json').write_text(json.dumps({'base_sha256':sha(a.archive),'archive_sha256':sha(lib),'changed_members':changed,'pipeline_source':source,'pipeline_source_sha256':sha(source),'patched_sha256':sha(patched),'command':c,'variant_header_sha256':sha(inc/'t245_shader_variant.h')},indent=2));print('PRODUCTION LIB PASS',sha(lib))
