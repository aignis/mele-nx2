"""PC T420: prepare upstream f952 objects and compatible replay harness, without rendering overlays.
Run in this directory with: python3 prepare.py --out /home/icasula/... (new directory),
then rebuild.py and run.py in that directory. Uses existing T409 bank and T5 CI build dependencies.
"""
from pathlib import Path
import argparse,json,subprocess,shlex
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();b=a.out;b.mkdir(exist_ok=False);t=Path(__file__).parent;root=t.resolve().parents[1];build=Path('/home/icasula/e3-t5-f952-20261123/build');up=build.parent/'upstream';cs=json.loads((build/'compile_commands.json').read_text())
assert subprocess.check_output(['git','-C',str(up),'rev-parse','HEAD'],text=True).strip()=='f952ac205b8b31f52e47c37a15e0b22b9558f2aa'
assert not subprocess.check_output(['git','-C',str(up),'diff','HEAD','--','src/video_core','src/shader_recompiler'])
selected=[c for c in cs if '/upstream/src/video_core/' in c['file'] or '/upstream/src/shader_recompiler/' in c['file']];(b/'upstream-commands.json').write_text(json.dumps(selected))
source=Path('/home/icasula/e3-t62-bank-20261125c/native/src');(b/'backend.cpp').write_bytes((source/'backend.cpp').read_bytes());subprocess.run(['patch','--batch',str(b/'backend.cpp'),str(t/'harness.patch')],check=True)
base=[x.replace('\\"','"') for x in shlex.split(next(c['command'] for c in cs if c['file'].endswith('/vk_rasterizer.cpp')))];base[1:1]=['-I'+str(up/'src'),'-DT8B_NATIVE_DIAGNOSTICS','-I'+str(source),'-I/home/icasula/e3-t62-ship-color/renderer/switch_videocore/abi','-I/home/icasula/e3-t62-ship-color','-I/home/icasula/e3-t62-bank-20261125c/pc-inc']
for n,src in [('backend',b/'backend.cpp'),('main',source/'main.cpp')]:
 c=base.copy();c[c.index('-c')+1]=str(src);c[c.index('-o')+1]=str(b/(n+'.o'))
 with (b/(n+'-compile.log')).open('w') as f:subprocess.run(c,cwd=build,stdout=f,stderr=f,check=True)
mp={'liverpool':'video_core/amdgpu/liverpool.cpp','buffer':'video_core/buffer_cache/buffer.cpp','fault_manager':'video_core/buffer_cache/fault_manager.cpp','pipeline_cache':'video_core/renderer_vulkan/vk_pipeline_cache.cpp','pipeline_serialization':'video_core/renderer_vulkan/vk_pipeline_serialization.cpp','presenter':'video_core/renderer_vulkan/vk_presenter.cpp','rasterizer':'video_core/renderer_vulkan/vk_rasterizer.cpp','shader_hle':'video_core/renderer_vulkan/vk_shader_hle.cpp','image':'video_core/texture_cache/image.cpp','texture':'video_core/texture_cache/texture_cache.cpp','cache_storage':'video_core/cache_storage.cpp','page_manager':'video_core/page_manager.cpp','emit_spirv_integer':'shader_recompiler/backend/spirv/emit_spirv_integer.cpp','shared_memory_barrier_pass':'shader_recompiler/ir/passes/shared_memory_barrier_pass.cpp'}
link=json.loads((root/'bank/commands.json').read_text())[-1];seen=set();out=[]
for x in link:
 if x.startswith('/home') and x.endswith('.o'):
  name=Path(x).stem
  if name in mp:x=next(c['output'] for c in cs if c['file'].endswith('/src/'+mp[name]))
  elif name in ['backend','main']:x=str(b/(name+'.o'))
 if x.endswith('.o'):
  if x in seen:continue
  seen.add(x)
 out.append(x)
obj=next(c['output'] for c in cs if c['file'].endswith('/video_core/buffer_cache/buffer_cache.cpp'))
if obj not in out:out.insert(out.index('-o'),obj)
(b/'link2.json').write_text(json.dumps(out))
for n in ['rebuild.py','run.py']:(b/n).write_bytes((t/n).read_bytes())
