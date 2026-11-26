from pathlib import Path
import json,subprocess,concurrent.futures
r=Path(__file__).resolve().parents[2];b=Path('/home/icasula/e3-t171-bank');ov=b/'overlay'
cmds=json.loads(Path('/home/icasula/e1-b5-finalclose-build-20261124/commands.json').read_text());base=next(x['command'] for x in cmds if '-c' in x['command'])
sources={'backend':r/'renderer/switch_videocore/abi/backend.cpp','serialization':ov/'src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp','pipeline_cache':ov/'src/video_core/renderer_vulkan/vk_pipeline_cache.cpp','cache_storage':ov/'src/video_core/cache_storage.cpp'}
def build(row):
 name,source=row;c=[x.replace('/home/icasula/e1-b5-finalclose-build-20261124/include',str(ov/'include')).replace('/home/icasula/e1-console-crash',str(r)) for x in base];c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(b/f'switch-{name}.o');c[1:1]=['-I'+str(ov/'include'),'-I'+str(r/'renderer/switch_videocore/include')]
 with (b/f'switch-{name}.log').open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
 return c
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:commands=list(pool.map(build,sources.items()))
(b/'switch-commands.json').write_text(json.dumps(commands,indent=2));print('SWITCH_4TU_PASS')
