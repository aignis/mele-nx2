from pathlib import Path
import json,subprocess,concurrent.futures,sys
r=Path(__file__).resolve().parents[2];bank=Path('/home/icasula/e1-t427-pc-bank');out=bank/'t498';build='/home/icasula/e3-t5-f952-20261123/build'
jobs=json.loads((bank/'uniform-jobs.json').read_text());extra=[];mapping={}
# All additional direct users of Rasterizer must share its new scanner layout.
for name,c,cwd in jobs:
 if not any(name.endswith('/'+x+'.o') for x in ['page_manager.cpp','vk_presenter.cpp','vk_shader_hle.cpp']):continue
 c=[x.replace(str(bank/'pc-include'),str(out/'include')) for x in c];c[1:1]=['-I'+str(r/'renderer/switch_videocore/include')]
 dest=out/Path(name).name;c[c.index('-o')+1]=str(dest);extra.append((c,cwd));mapping[Path(name).name]=str(dest)
def run(job):
 c,cwd=job;dest=Path(c[c.index('-o')+1]);p=subprocess.run(c,cwd=cwd,capture_output=True,text=True);dest.with_suffix('.log').write_text(p.stdout+p.stderr);print(dest.name,p.returncode,flush=True);return p.returncode
if '--reg-only' not in sys.argv: assert not any(concurrent.futures.ThreadPoolExecutor(3).map(run,extra))
for mode in ['before','after']:
 cmds=json.loads((out/mode/'commands.json').read_text());link=cmds[-1];link=[mapping.get(Path(x).name,x) if x.endswith('.o') else x for x in link]
 subprocess.run(link,cwd=build,check=True)
# Recompile the final regression source and relink the regression binary coherently.
selected=json.loads((out/'jobs.json').read_text());c=list(selected[0][1]);c[c.index('-c')+1]=str(r/'renderer/switch_videocore/tests/dirty_scanner_regressions.cpp');c[c.index('-o')+1]=str(out/'regressions.o');assert run((c,build))==0
link=json.loads((bank/'link-uniform.json').read_text());replace={Path(n).name:str(out/Path(n).name) for n,_,_ in selected};replace.update(mapping)
for a,b in [('buffer.o','buffer_cache.cpp.o'),('texture.o','texture_cache.cpp.o'),('rasterizer.o','vk_rasterizer.cpp.o'),('liverpool.o','liverpool.cpp.o'),('bink_main.o','regressions.o')]:replace[a]=str(out/b)
link=[replace.get(Path(x).name,x) if x.endswith('.o') else x for x in link];link.append(str(out/'diag.o'));link[link.index('-o')+1]=str(out/'regressions');subprocess.run(link,cwd=build,check=True)
