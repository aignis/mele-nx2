from pathlib import Path
import subprocess,json,shutil,hashlib,sys,concurrent.futures,tempfile
R=Path(__file__).resolve().parents[1];O=R/'out/t1059';O.mkdir(parents=True,exist_ok=True)
B=Path('/home/icasula/e1-t1024-instrumentation/out/t1024');tree=O/'tree'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>20*1024**3
if not tree.exists():shutil.copytree(B/'tree',tree,symlinks=True)
for rel in ['shader_recompiler/frontend/decode.h','shader_recompiler/frontend/fetch_shader.cpp','video_core/renderer_vulkan/vk_pipeline_cache.cpp','video_core/renderer_vulkan/vk_pipeline_serialization.cpp']:
 shutil.copy2(B/'tree'/rel,tree/rel)
sys.path.insert(0,str(R/'scripts'));from t1059_capture_overlay import generate
generate(tree,R)
shutil.copy2(R/'scripts/t8_srt_runtime.h',tree/'shader_recompiler/ir/passes/srt_runtime.h')
# The 87 serialization overlay is authoritative (including portable478 SRT).
s=R/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp'
old=(tree/'video_core/renderer_vulkan/vk_pipeline_serialization.cpp').read_text();new=s.read_text();a=new.index('void RegisterShaderMeta(');b=new.index('\nvoid RegisterShaderBinary',a)
x=old.index('void RegisterShaderMeta(');y=old.index('\nvoid RegisterShaderBinary',x)
(tree/'video_core/renderer_vulkan/vk_pipeline_serialization.cpp').write_text('#include "t1059_shader_capture.h"\n'+old[:x]+new[a:b]+old[y:])
identity=tree/'t8_cache_identity.h'
identity.write_text('#pragma once\n#define T8_CACHE_ID \"'+hashlib.sha256((identity.read_text()+'89-shader-input-capture-ME1'+(tree/'t1059_shader_capture.h').read_text()).encode()).hexdigest()+'\"\n')
delta={str(f.relative_to(tree)) for f in tree.rglob('*') if f.is_file() and (not (B/'tree'/f.relative_to(tree)).exists() or sha(f)!=sha(B/'tree'/f.relative_to(tree)))}
jobs=[]
for f in B.glob('*.o.json'):
 c=json.loads(f.read_text());dep=B/(f.name[:-5]+'.d')
 if not dep.exists():continue
 deps=dep.read_text().replace(chr(92)+chr(10),' ').split()[1:]
 if not any(str(B/'tree'/d) in deps for d in delta):continue
 name=f.name[:-5];c=[x.replace(str(B/'tree'),str(tree)) for x in c];c[c.index('-o')+1]=str(O/name);c[c.index('-MF')+1]=str(O/(name+'.d'));jobs.append((name,c))
def build(job):
 n,c=job
 dep=O/(n+'.d');obj=O/n;recipe=O/(n+'.json')
 recipe.write_text(json.dumps(c));
 before={x:sha(x) for x in dep.read_text().replace(chr(92)+chr(10),' ').split()[1:]} if dep.exists() else {}
 with (O/(n+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=log,check=True)
 after={x:sha(x) for x in dep.read_text().replace(chr(92)+chr(10),' ').split()[1:]}
 assert all(after.get(x)==h for x,h in before.items()), 'dependency changed during compilation: '+n
 (O/(n+'.compiled-deps.json')).write_text(json.dumps(after))
 return n
print('REBUILD',len(jobs),'DELTA',sorted(delta),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for n in pool.map(build,jobs):print('BUILT',n,flush=True)
lib=O/'libshadps4_videocore_sw2.a';source=Path('/mnt/v/masseffect/me1-sw2/out/t1030/7e81a204/libshadps4_videocore_sw2.a');shutil.copy2(source,lib)
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';subprocess.run([ar,'r',str(lib),*[str(O/n) for n,c in jobs]],check=True);subprocess.run([ar,'s',str(lib)],check=True)
with tempfile.TemporaryDirectory(dir=O) as tmp:
 subprocess.run([ar,'x',str(lib)],cwd=tmp,check=True);members={x.name:sha(x) for x in Path(tmp).iterdir()}
(O/'receipt.json').write_text(json.dumps(dict(base='5f8dedd2',base_library_sha256=sha(source),library_sha256=sha(lib),members=members,rebuilt=[n for n,c in jobs],delta=sorted(delta)),indent=2))
print('PASS library',sha(lib),flush=True)
