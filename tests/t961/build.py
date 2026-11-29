from pathlib import Path
import subprocess,json,shutil,hashlib,os
r=Path(__file__).resolve().parents[2];o=r/'out/t961';o.mkdir(parents=True,exist_ok=True)
b=Path(os.environ.get('T961_BASE','/home/icasula/e2-t73-offline-reader/out/t73/library'))
prepared=b.parents[1]/'t791-prepare'
def free_check():
 ps='/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe'
 free=int(subprocess.check_output([ps,'-NoProfile','-Command','(Get-PSDrive C).Free'],text=True).strip())
 assert free>=20*1024**3,f'C: free {free} below 20 GiB; compilation paused'
 return free
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before=free_check();tree=o/'tree'
if not tree.exists():shutil.copytree(b/'tree',tree,symlinks=True)
inc=r/'renderer/switch_videocore/include'
for name in ['t791_prepare.h','t961_progress.h']:shutil.copy2(inc/name,tree/name)
changed={'backend.cpp':r/'renderer/switch_videocore/abi/backend.cpp',
 'video_core/cache_storage.cpp':r/'renderer/switch_videocore/nro32/src/video_core/cache_storage.cpp',
 'video_core/renderer_vulkan/vk_pipeline_serialization.cpp':r/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp'}
objects=[];recipes=[]
for rel,source in changed.items():
 free_check();shutil.copy2(source,tree/rel)
 name='backend.cpp.o' if rel=='backend.cpp' else 'src__'+rel.replace('/','__')+'.o'
 cmd=json.loads((b/(name+'.json')).read_text());cmd=[x.replace(str(b),str(o)) for x in cmd]
 (o/(name+'.json')).write_text(json.dumps(cmd,indent=2))
 with (o/(name+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
 objects.append(o/name);recipes.append(dict(source=str(source),sha256=sha(source),object=name,object_sha256=sha(o/name),recipe=name+'.json'))
 print('SWITCH PASS',rel,flush=True)
lib=o/'libshadps4_videocore_sw2.a';base=prepared/lib.name
assert base.exists(),'preserved T791 library required'
shutil.copy2(base,lib);ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
subprocess.run([ar,'r',str(lib),*map(str,objects)],check=True);subprocess.run([ar,'s',str(lib)],check=True)
# Verify actual archive members, not merely compile receipts.
for obj in objects:
 assert subprocess.check_output([ar,'p',str(lib),obj.name])==obj.read_bytes()
receipt=dict(base=str(base),base_sha256=sha(base),library=str(lib),sha256=sha(lib),objects=recipes,headers={name:sha(tree/name) for name in ['t791_prepare.h','t961_progress.h']},compiler=subprocess.check_output([str('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++'),'--version'],text=True).splitlines()[0],free_before=before,free_after=free_check(),physical_validation=False)
(o/'delivery.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('DELIVERY',lib,flush=True)
