from pathlib import Path
import json,subprocess,sys,importlib.util,concurrent.futures
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);repo=Path(__file__).resolve().parents[2];sys.path.insert(0,str(repo/'scripts'));from t106_graphics_overlay import patch_rasterizer,patch_profile,patch_integer
base=Path('/home/icasula/e3-t77-bank-20261125a');up=Path('/home/icasula/e3-t5-f952-20261123/upstream');cmds=json.loads((base/'commands.json').read_text());cc=cmds[0]['command'];link=cmds[1]['command'].copy()
sources={'rasterizer':patch_rasterizer((base/'stages-rasterizer.cpp').read_text()),'pipeline_cache':patch_profile(Path('/home/icasula/e3-t62-bank-20261125c/src/video_core/renderer_vulkan/vk_pipeline_cache.cpp').read_text()),'emit_spirv_integer':patch_integer((up/'src/shader_recompiler/backend/spirv/emit_spirv_integer.cpp').read_text()),'shared_memory_barrier_pass':(repo/'renderer/switch_videocore/patches/t106_shared_memory_barrier_pass.cpp').read_text()}
commands=[]
for name,text in sources.items():
 (bank/(name+'.cpp')).write_text(text);c=cc.copy();c[c.index('-c')+1]=str(bank/(name+'.cpp'));c[c.index('-o')+1]=str(bank/(name+'.o'));commands.append(c)
 def_unused=None

def build(c):
 name=Path(c[c.index('-c')+1]).stem
 with (bank/(name+'.log')).open('w') as f:subprocess.run(c,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f,check=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(build,commands))
for name in sources:
 suffix='stages-rasterizer.o' if name=='rasterizer' else 'native/pipeline_cache.o' if name=='pipeline_cache' else name+'.cpp.o';matches=[i for i,x in enumerate(link) if x.endswith(suffix)];assert len(matches)==1,(name,matches);link[matches[0]]=str(bank/(name+'.o'))
link[link.index('-o')+1]=str(bank/'replay')
with (bank/'link.log').open('w') as f:subprocess.run(link,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f,check=True)
(bank/'commands.json').write_text(json.dumps(commands+[link],indent=2));print(bank/'replay')
