from pathlib import Path
import json,subprocess,os,hashlib
r=Path(__file__).resolve().parents[2];o=r/'out/t118';cmds=json.loads((o/'commands.json').read_text());c=next(x['command'] for x in cmds if x['name']=='vk_pipeline_cache');lib=o/'libshadps4_videocore_sw2.a';updates={}
for name,src in [('src__video_core__cache_storage.cpp.o',o/'overlay/src/video_core/cache_storage.cpp'),('backend.cpp.o',r/'renderer/switch_videocore/abi/backend.cpp')]:
 cmd=c.copy();cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(o/name);cmd[cmd.index('-MF')+1]=str(o/name)+'.d'
 with (o/(name+'.log')).open('w') as f:p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 assert p.returncode==0,name;updates[name]=dict(command=cmd,sha256=hashlib.sha256((o/name).read_bytes()).hexdigest());print(name,flush=True)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(lib),*[str(o/n) for n in updates]],check=True);subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ranlib','-D',str(lib)],check=True)
(o/'cache-consumers.json').write_text(json.dumps(updates,indent=2));print('CACHE_ID_CONSUMERS_PASS',flush=True)
