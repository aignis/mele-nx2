from pathlib import Path
import subprocess,json,shutil,concurrent.futures
repo=Path(__file__).resolve().parents[2];base=Path('/home/icasula/e3-t409-shepard-pc/bank/t462');out=Path('/home/icasula/e3-t471-pc');out.mkdir(exist_ok=True)
shutil.copytree(base/'src',out/'src',dirs_exist_ok=True);shutil.copytree(base/'upstream',out/'upstream',dirs_exist_ok=True)
commands=json.loads((base/'commands.json').read_text());jobs=[]
for c in commands[:-1]:
 c=[x.replace(str(base),str(out)) for x in c];c[1:1]=['-I'+str(repo/'renderer/switch_videocore/include'),'-I'+str(repo/'renderer/switch_videocore/diagnostics'),'-I'+str(repo/'runtime/switch/source')]
 src=Path(c[c.index('-c')+1]);original=Path(str(src).replace(str(out),str(base)))
 if original.exists():shutil.copy2(original,src)
 if src.name=='texture_cache.cpp':
  s=src.read_text();s='#include "t8_diag_switches.h"\n'+s
  s=s.replace('image.info.guest_address != address','T8::Diag::Get(T8_DIAG_COMPUTE)==T8_COMPUTE_BASE_ADDR && image.info.guest_address != address')
  a=s.index('void TextureCache::GarbageCollectImages()');b=s.index('void TextureCache::GarbageCollectSamplers()',a);part=s[a:b]
  for n in ['trigger_gc_memory','pressure_gc_memory','critical_gc_memory']:part=part.replace(n,'T8::Diag::GcThreshold('+n+')')
  src.write_text(s[:a]+part+s[b:])
 if src.name=='vk_pipeline_cache.cpp':
  import re
  s='#include "t8_diag_switches.h"\n'+src.read_text();s=re.sub(r'(vk::ShaderModule PipelineCache::CompileModule\([^\{]+\{)',r'\1\n    T8::Diag::Compiling compiling_scope;',s);src.write_text(s)
 jobs.append(c)
# Add timestamp scheduler and independent C API using the bank's CI toolchain flags.
c=list(jobs[0]);c[c.index('-c')+1]=str(repo/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp');c[c.index('-o')+1]=str(out/'scheduler.o');jobs.append(c)
c=list(jobs[0]);c[c.index('-c')+1]=str(repo/'renderer/switch_videocore/diagnostics/t8_diag_switches.cpp');c[c.index('-o')+1]=str(out/'diag.o');jobs.append(c)
def run(c):
 dest=Path(c[c.index('-o')+1]);r=subprocess.run(c,cwd='/home/icasula/e3-t5-f952-20261123/build',capture_output=True,text=True);dest.with_suffix('.log').write_text(r.stdout+r.stderr);print(dest.name,r.returncode,flush=True);return r.returncode
results=list(concurrent.futures.ThreadPoolExecutor(3).map(run,jobs));assert not any(results)
link=[x.replace(str(base),str(out)) for x in commands[-1]]
link=[str(out/'scheduler.o') if x.endswith('/vk_scheduler.cpp.o') else x for x in link]
link.append(str(out/'diag.o'))
r=subprocess.run(link,cwd='/home/icasula/e3-t5-f952-20261123/build',capture_output=True,text=True);(out/'link.log').write_text(r.stdout+r.stderr);assert r.returncode==0
(out/'commands.json').write_text(json.dumps(jobs+[link],indent=2))
