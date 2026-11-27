"""Compile the three native-import consumers in one tree, without mutating archives."""
from pathlib import Path
from t588_srt_format import prepare
import shutil,subprocess,json,sys,concurrent.futures,hashlib
r=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
base=Path('/home/icasula/e3-t529-nro49-build');tree=out/'tree'
shutil.copytree(base/'tree',tree,symlinks=True,ignore=shutil.ignore_patterns('src'))
for rel in ['nro32/src','include','diagnostics']:shutil.copytree(r/'renderer/switch_videocore'/rel,tree,dirs_exist_ok=True)
(tree/'src').symlink_to('.')
prepare(tree,r,(tree/'video_core/renderer_vulkan/vk_pipeline_serialization.cpp').read_text(),out/'cache-identity.json')
jobs=[]
for rel in ['cache_storage.cpp','renderer_vulkan/vk_pipeline_cache.cpp','renderer_vulkan/vk_pipeline_serialization.cpp']:
 name='src__video_core__'+rel.replace('/','__')+'.o';cmd=json.loads((base/(name+'.json')).read_text());cmd=[x.replace(str(base/'tree'),str(tree)) for x in cmd]
 cmd[cmd.index('-c')+1]=str(tree/'video_core'/rel);cmd[cmd.index('-o')+1]=str(out/name);cmd[cmd.index('-MF')+1]=str(out/(name+'.d'));jobs.append((name,cmd))
(out/'commands.json').write_text(json.dumps(jobs,indent=2))
def go(job):
 name,cmd=job
 with (out/(name+'.log')).open('w') as f:p=subprocess.run(cmd,stdout=f,stderr=f)
 assert p.returncode==0,name
 deps=(out/(name+'.d')).read_text();assert str(base/'tree') not in deps and str(r) not in deps
 return {'object':name,'status':'PASS','sha256':hashlib.sha256((out/name).read_bytes()).hexdigest()}
result=list(concurrent.futures.ThreadPoolExecutor(3).map(go,jobs));(out/'result.json').write_text(json.dumps({'consumers':result,'archive_updated':False,'nro_generated':False},indent=2));print(result)
