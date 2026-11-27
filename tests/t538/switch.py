from pathlib import Path
import json,subprocess,concurrent.futures
r=Path(__file__).resolve().parents[2];out=r/'out/t538-switch';out.mkdir(parents=True,exist_ok=True);base=Path('/home/icasula/e3-t529-nro49-build')
jobs=[]
for name in ['cache_storage.cpp','vk_pipeline_cache.cpp','vk_pipeline_serialization.cpp','backend.cpp','platform.cpp']:
 candidates=[f for f in base.glob('*.o.json') if (f.name==name+'.o.json' or f.name.endswith('__'+name+'.o.json'))];
 if name=="platform.cpp" and not candidates:candidates=[base/"backend.cpp.o.json"]
 assert len(candidates)==1,(name,candidates)
 c=json.loads(candidates[0].read_text());c=[str(r/'renderer/switch_videocore/include/t8_guest_memory.h') if x==str(base/'tree/t8_guest_memory.h') else x for x in c];c[1:1]=['-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'runtime/switch/source')]
 src=next((r/'renderer/switch_videocore').rglob(name));c[c.index('-c')+1]=str(src);c[c.index('-o')+1]=str(out/(name+'.o'));c[c.index('-MF')+1]=str(out/(name+'.d'));jobs.append(c)
def run(c):
 result=subprocess.run(c,cwd=r,capture_output=True,text=True);Path(c[c.index('-o')+1]+'.log').write_text(result.stdout+result.stderr);print(Path(c[c.index('-c')+1]).name,result.returncode,flush=True);return result.returncode
assert not any(concurrent.futures.ThreadPoolExecutor(2).map(run,jobs))
