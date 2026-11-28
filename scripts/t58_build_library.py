from pathlib import Path
import subprocess,json,shutil,concurrent.futures
r=Path(__file__).resolve().parents[1];o=r/'out/t58';base=Path('/home/icasula/e2-integration-me1/out/nro54-library');new=o/'library';new.mkdir(parents=True,exist_ok=True)
shutil.copytree(base/'tree',new/'tree',symlinks=True,dirs_exist_ok=True)
for src in ['include','diagnostics','nro32/src']:
 shutil.copytree(r/'renderer/switch_videocore'/src,new/'tree',dirs_exist_ok=True)
shutil.copyfile(r/'renderer/switch_videocore/abi/backend.cpp',new/'tree/backend.cpp')
names=['backend.cpp.o','src__video_core__buffer_cache__buffer.cpp.o','src__video_core__renderer_vulkan__vk_scheduler.cpp.o','src__video_core__renderer_vulkan__vk_rasterizer.cpp.o','src__video_core__renderer_vulkan__vk_instance.cpp.o']
def compile(n):
 f=base/(n+'.json')
 if not f.exists():
  f=Path('/home/icasula/e3-t529-nro49-build')/(n+'.json')
 cmd=json.loads(f.read_text());cmd=[x.replace(str(f.parent/'tree'),str(new/'tree')).replace(str(f.parent),str(new)) for x in cmd]
 cmd[1:1]=['-DT577_ENABLE=1','-MD'];cmd[cmd.index('-MF')+1]=str(new/(n+'.d'));cmd[cmd.index('-o')+1]=str(new/n)
 (new/(n+'.json')).write_text(json.dumps(cmd,indent=2))
 with (new/(n+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
 print('COMPILED',n,flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as p:list(p.map(compile,names))
lib=new/'libshadps4_videocore_sw2.a';shutil.copyfile(base/lib.name,lib);ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';subprocess.run([ar,'r',str(lib),*[str(new/n) for n in names]],check=True);subprocess.run([ar,'s',str(lib)],check=True)
