from pathlib import Path
import json,subprocess,concurrent.futures,sys,shutil
assert sys.argv[1] == 'after', 'T507 reference is read-only; build only after'
repo=Path(__file__).resolve().parents[2]; base=Path('/home/icasula/e3-t471-pc'); build='/home/icasula/e3-t5-f952-20261123/build'
variant=sys.argv[1]; out=Path('/home/icasula/e1-t427-pc-bank/t529')/variant;out.mkdir(parents=True,exist_ok=True)
reference=out.parent/'before'
if not reference.exists(): reference.symlink_to('/home/icasula/e1-t427-pc-bank/t507/after',target_is_directory=True)
inc=out/'include';inc.mkdir(exist_ok=True)
shutil.copytree(repo/'renderer/switch_videocore/nro32/include',inc,dirs_exist_ok=True)
for f in Path('/home/icasula/e1-t427-pc-bank/t484/include').rglob('*.h'):
 rel=f.relative_to('/home/icasula/e1-t427-pc-bank/t484/include')
 if rel.parts[0] in ['shader_recompiler','sirit']:continue
 dst=inc/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dst)
shutil.copytree(repo/'renderer/switch_videocore/nro32/include',inc,dirs_exist_ok=True)
commands=json.loads((base/'commands.json').read_text()); jobs=[];mapping={}
for c in commands[:-1]:
 src=Path(c[c.index('-c')+1]);name=src.name
 if name not in ['rasterizer.cpp','texture_cache.cpp']:continue
 c=list(c);c[1:1]=['-I'+str(inc),'-I'+str(repo/'renderer/switch_videocore/include'),'-I'+str(repo/'renderer/switch_videocore/abi')]
 dest=out/(name+'.o');mapping[c[c.index('-o')+1]]=str(dest);c[c.index('-o')+1]=str(dest)
 if name=='rasterizer.cpp': c[c.index('-c')+1]=str(repo/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_rasterizer.cpp')
 else: c[c.index('-c')+1]=str(repo/'renderer/switch_videocore/nro32/src/video_core/texture_cache/texture_cache.cpp')
 jobs.append(c)
extra=json.loads(Path('/home/icasula/e1-t427-pc-bank/uniform-jobs.json').read_text())
template=list(commands[0])
for suffix,source,oldobj in [
 ('buffer_cache.cpp',str(repo/'renderer/switch_videocore/nro32/src/video_core/buffer_cache/buffer_cache.cpp'),'CMakeFiles/shadps4.dir/src/video_core/buffer_cache/buffer_cache.cpp.o'),
 ('image.cpp',str(repo/'renderer/switch_videocore/nro32/src/video_core/texture_cache/image.cpp'),'CMakeFiles/shadps4.dir/src/video_core/texture_cache/image.cpp.o'),
 ('liverpool.cpp','/home/icasula/e1-t427-pc-bank/t464-final.cpp','CMakeFiles/shadps4.dir/src/video_core/amdgpu/liverpool.cpp.o'),
 ('vk_pipeline_cache.cpp',str(base/'src/video_core/renderer_vulkan/vk_pipeline_cache.cpp'),str(base/'077.o'))]:
 c=list(template);c[1:1]=['-I'+str(inc),'-I'+str(repo/'renderer/switch_videocore/include')]
 c[c.index('-c')+1]=source;c[c.index('-o')+1]=str(out/(suffix+'.o'));mapping[oldobj]=str(out/(suffix+'.o'))
 jobs.append(c)
# Rebuild every direct Rasterizer user and the changed tile manager with one header set.
for header in ['tile_manager.h']:
 source=repo/'renderer/switch_videocore/nro32/include/video_core/texture_cache'/header
 if source.exists():
  dst=inc/'video_core/texture_cache'/header;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dst)
for name,c,cwd in extra:
 if not any(name.endswith('/'+x+'.o') for x in ['vk_scheduler.cpp','page_manager.cpp','vk_presenter.cpp','vk_shader_hle.cpp','tile_manager.cpp']):continue
 c=list(c);c[1:1]=['-I'+str(inc),'-I'+str(repo/'renderer/switch_videocore/include'),'-I'+str(repo/'runtime/switch/source')]
 if 'vk_scheduler.cpp' in name:c[c.index('-c')+1]=str(repo/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp')
 if 'tile_manager.cpp' in name and variant=='after':c[c.index('-c')+1]=str(repo/'renderer/switch_videocore/nro32/src/video_core/texture_cache/tile_manager.cpp')
 original=c[c.index('-o')+1];dest=out/Path(name).name;c[c.index('-o')+1]=str(dest);mapping[original]=str(dest);mapping[name]=str(dest);jobs.append(c)
# Emit profile from the backend while its context is still live, before reset.
src=(repo/'renderer/switch_videocore/abi/backend.cpp').read_text()
src=src.replace('if(shutdown.drain_completed) {context.reset();T8::Cache::Report();}','''if(shutdown.drain_completed) {
 LiftVcProfile profile{};T8::Profile::snapshots.Read(profile);

 std::fprintf(stderr,"T484 rt_reuploads=%llu bytes_hashed=%llu scan_ns=%llu frames=%llu\\n",(unsigned long long)T8::Profile::rt_reuploads.load(),(unsigned long long)profile.bytes_hashed,(unsigned long long)profile.S_scan_ns,(unsigned long long)profile.frames);
 context.reset();
 }''')
src=src.replace('invalidations.Open(0,UINT64_MAX);','invalidations.Open(0,UINT64_MAX); T8::Diag::options[T8_DIAG_HASH]='+('T8_HASH_TRACKED')+';')
(out/'backend.cpp').write_text(src)
c=json.loads(Path('/home/icasula/e3-t409-shepard-pc/bank/t420/harness-commands.json').read_text())[0]
c=[x for x in c if not x.startswith('-I/home/icasula/e3-t62')];c[1:1]=['-I'+str(inc),'-I'+str(repo/'renderer/switch_videocore/abi')];c[1:1]=['-I'+str(repo/'renderer/switch_videocore/include'),'-I'+str(repo),'-I'+str(inc),'-I'+str(base/'src'),'-I'+str(repo/'renderer/switch_videocore/abi')]
c[c.index('-c')+1]=str(out/'backend.cpp');c[c.index('-o')+1]=str(out/'backend.o');mapping['/home/icasula/e3-t409-shepard-pc/bank/t420/backend.o']=str(out/'backend.o');
jobs.append(c)
for c in jobs:
 c[1:1]=['-I'+str(repo/'renderer/switch_videocore/include')]
 c[1:1]=['-I'+str(repo/'renderer/switch_videocore/diagnostics'),'-I'+str(repo/'runtime/switch/source')]
def run(c):
 if len(sys.argv)>2 and sys.argv[2]=='--texture-only' and Path(c[c.index('-c')+1]).name!='texture_cache.cpp':return 0
 if len(sys.argv)>2 and sys.argv[2]=='--tile-only' and Path(c[c.index('-c')+1]).name!='tile_manager.cpp':return 0
 if len(sys.argv)>2 and sys.argv[2]=='--changed-only' and Path(c[c.index('-c')+1]).name not in ['vk_rasterizer.cpp','buffer_cache.cpp']:return 0
 if len(sys.argv)>2 and (sys.argv[2]=='--link-only' or (sys.argv[2]=='--backend-only' and Path(c[c.index('-c')+1]).name!='backend.cpp')):return 0
 r=subprocess.run(c,cwd=build,capture_output=True,text=True);Path(c[c.index('-o')+1]+'.log').write_text(r.stdout+r.stderr);print(Path(c[c.index('-c')+1]).name,r.returncode,flush=True);return r.returncode
assert not any(concurrent.futures.ThreadPoolExecutor(3).map(run,jobs))

for entry in json.loads(Path('/home/icasula/e3-t409-shepard-pc/bank/t435/provenance.json').read_text()):
 if entry['original_output'] in mapping:mapping[entry['output']]=mapping[entry['original_output']]
link=[mapping.get(x,x) for x in commands[-1]];link[link.index('-o')+1]=str(out/'replay')
r=subprocess.run(link,cwd=build,capture_output=True,text=True);(out/'link.log').write_text(r.stdout+r.stderr);assert r.returncode==0
(out/'commands.json').write_text(json.dumps(jobs+[link],indent=2))
