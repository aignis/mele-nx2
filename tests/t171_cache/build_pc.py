from pathlib import Path
import os,json,subprocess,concurrent.futures
r=Path(__file__).resolve().parents[2];b=Path('/home/icasula/e3-t171-bank');ov=b/'overlay'
env=dict(os.environ,T8_OVERLAY_ROOT=str(ov),T8_DRAIN_OVERLAY_INPUT=str(r/'scripts/t8_drain_overlay.py'),T8_DRAIN_LIBRARY='/home/icasula/e2-integration-09-b5-2c0-oom/out/candidate09-library-closure/libshadps4_videocore_sw2.a')
with (b/'overlay.log').open('w') as f:subprocess.run(['python3','-B',str(r/'scripts/t8_prepare_overlay.py')],env=env,stdout=f,stderr=f,check=True)
native_inc=b/'native-include';native_inc.mkdir(exist_ok=True)
import shutil
for header in ['t8_cache_io.h','t8_cache_identity.h']:
 source=r/'renderer/switch_videocore/include'/header if header=='t8_cache_io.h' else ov/'include'/header
 shutil.copy2(source,native_inc/header)
commands=json.loads(Path('/home/icasula/e3-t62-bank-20261125c/commands.json').read_text());final=json.loads(Path('/home/icasula/e3-t106-final/commands.json').read_text());replacements={};build=[]
for name in ['pipeline_cache','pipeline_serialization','cache_storage']:
 c=next(x['command'].copy() for x in commands if '-c' in x.get('command',[]) and x['command'][x['command'].index('-o')+1].endswith('/'+name+'.o'))
 rel=Path(c[c.index('-c')+1].split('/src/',1)[1])
 source=Path('/home/icasula/e3-t106-final/pipeline_cache.cpp') if name=='pipeline_cache' else Path(c[c.index('-c')+1]);
 if name=='pipeline_serialization':
  text=source.read_text();text='#include <chrono>\n'+text;text=text.replace('void PipelineCache::WarmUp() {', 'void PipelineCache::WarmUp() { struct Timer { std::chrono::steady_clock::time_point t=std::chrono::steady_clock::now(); ~Timer(){std::fprintf(stderr,"T171_PRECOMPILE workers=1 elapsed_us=%lld\\n",(long long)std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-t).count());}} timer;');source=b/'native-serialization.cpp';source.write_text(text)
 c[c.index('-c')+1]=str(source);old=c[c.index('-o')+1];c[c.index('-o')+1]=str(b/(name+'.o'));c[1:1]=['-I'+str(native_inc)];replacements[old]=str(b/(name+'.o'));build.append((name,c))
# Time the first submit through completed presentation/readback, distinct from GPU timestamps.
c=next(x['command'].copy() for x in commands if '-c' in x.get('command',[]) and x['command'][x['command'].index('-o')+1].endswith('/main.o'))
text=Path(c[c.index('-c')+1]).read_text();text='#include <chrono>\n'+text;text=text.replace('  for(auto sub:cap.submits)', '  const auto frame_start=std::chrono::steady_clock::now();\n  for(auto sub:cap.submits)',1);text=text.replace('trace("present",lift_vc_present(0,1));','trace("present",lift_vc_present(0,1));std::fprintf(stderr,"T171_FRAME host_submit_present_readback_us=%lld gpu_timestamp=0\\n",(long long)std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-frame_start).count());',1)
source=b/'main.cpp';source.write_text(text);c[c.index('-c')+1]=str(source);old=c[c.index('-o')+1];c[c.index('-o')+1]=str(b/'main.o');replacements[old]=str(b/'main.o');build.append(('main',c))
# Native ABI adapter preserves the diagnostic runner contract. Production Switch uses current backend.cpp.
p=Path('/home/icasula/e3-t62-ship-color/renderer/switch_videocore/abi/backend.cpp');text=p.read_text().replace('context.reset();','context.reset();T8::Cache::Report();');(b/'backend.cpp').write_text(text)
c=next(x['command'].copy() for x in commands if '-c' in x.get('command',[]) and x['command'][x['command'].index('-o')+1].endswith('/backend.o'));old=c[c.index('-o')+1];c[c.index('-c')+1]=str(b/'backend.cpp');c[c.index('-o')+1]=str(b/'backend.o');c[1:1]=['-I'+str(native_inc)];replacements[old]=str(b/'backend.o');build.append(('backend',c))
def run(row):
 name,c=row
 with (b/(name+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(run,build))
c=final[-1].copy();c=[replacements.get(x,x) for x in c];c[c.index('-o')+1]=str(b/'replay');c=[str(b/'pipeline_cache.o') if x=='/home/icasula/e3-t106-final/pipeline_cache.o' else x for x in c]
with (b/'link.log').open('w') as f:subprocess.run(c,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f,check=True)
(b/'pc-commands.json').write_text(json.dumps(build+[('link',c)],indent=2));print('PC_BUILD_PASS')
