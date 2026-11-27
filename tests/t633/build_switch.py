from pathlib import Path
import shutil,json,subprocess,concurrent.futures,sys,hashlib
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
# Baseline supplies unchanged upstream glue; all project overlays come from r.
base=Path('/home/icasula/e3-t529-nro49-build');tree=out/'tree'
shutil.copytree(base/'tree',tree,symlinks=True,ignore=shutil.ignore_patterns('src'))
for source in ['nro32/src','include','diagnostics']:
 shutil.copytree(r/'renderer/switch_videocore'/source,tree,dirs_exist_ok=True)
(tree/'src').symlink_to('.')
# Preserve repository-relative includes for diagnostics (one tree).
for directory in ['renderer/switch_videocore/diagnostics','runtime/switch/source']:
 shutil.copytree(r/directory,tree/directory,dirs_exist_ok=True)
jobs=[]
for enabled in [1]:
 for key in ['vk_rasterizer','backend']:
  prefix='src__video_core__renderer_vulkan__'
  cmd=json.loads((base/('backend.cpp.o.json' if key=='backend' else prefix+key+'.cpp.o.json')).read_text());cmd=[x.replace(str(base/'tree'),str(tree)) for x in cmd]
  cmd[1:1]=['-DT577_ENABLE='+str(enabled),'-MD']
  src=tree/('video_core/renderer_vulkan/'+key+'.cpp')

  if key=='backend':
   src=tree/'backend.cpp';shutil.copyfile(r/'renderer/switch_videocore/abi/backend.cpp',src)
  name=key+'-'+str(enabled);cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(out/(name+'.o'));cmd[cmd.index('-MF')+1]=str(out/(name+'.d'));jobs.append((name,cmd))
(out/'jobs.json').write_text(json.dumps(jobs,indent=2))
def go(job):
 name,cmd=job
 with (out/(name+'.log')).open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=log)
 assert p.returncode==0,name
 deps=(out/(name+'.d')).read_text();assert str(base/'tree') not in deps and str(r) not in deps
 return {'name':name,'status':'PASS','sha256':hashlib.sha256((out/(name+'.o')).read_bytes()).hexdigest()}
results=list(concurrent.futures.ThreadPoolExecutor(3).map(go,jobs))
(out/'result.json').write_text(json.dumps(results,indent=2));print(results)
