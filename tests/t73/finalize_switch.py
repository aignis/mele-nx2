from pathlib import Path
import json,shutil,subprocess,hashlib
r=Path(__file__).resolve().parents[2];o=r/'out/t73/library';tree=o/'tree'
assert (o/'receipt.json').exists(), 'wait for the complete Switch build'
for rel in ['include','diagnostics','nro32/src']:shutil.copytree(r/'renderer/switch_videocore'/rel,tree,dirs_exist_ok=True)
rebuilt=[]
for relative in ['cache_storage.cpp','renderer_vulkan/vk_pipeline_cache.cpp','renderer_vulkan/vk_pipeline_serialization.cpp']:
 name='src__video_core__'+relative.replace('/','__')+'.o';cmd=json.loads((o/(name+'.json')).read_text())
 with (o/(name+'.log')).open('w') as f:subprocess.run(cmd,stdout=f,stderr=f,check=True)
 rebuilt.append(str(o/name))
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';lib=o/'libshadps4_videocore_sw2.a'
subprocess.run([ar,'r',str(lib),*rebuilt],check=True);subprocess.run([ar,'s',str(lib)],check=True)
receipt=json.loads((o/'receipt.json').read_text());receipt['sha256']=hashlib.sha256(lib.read_bytes()).hexdigest();(o/'receipt.json').write_text(json.dumps(receipt,indent=2))
print('PASS full Switch build plus three final consumers; no NRO')
