from pathlib import Path
import json,subprocess
b=Path(__file__).resolve().parents[2]/'bank/t435';build=Path('/home/icasula/e3-t5-f952-20261123/build')
import shlex
cs=json.loads((b.parent/'t420/upstream-commands.json').read_text())
for idx,c in enumerate(cs):
 if not c['file'].endswith(('/vk_pipeline_cache.cpp','/vk_graphics_pipeline.cpp')):continue
 cmd=[x.replace('\\"','"') for x in shlex.split(c['command'])];cmd.insert(1,'-I'+str(b/'src'));cmd[cmd.index('-c')+1]=str(b/'src'/Path(c['file']).relative_to('/home/icasula/e3-t5-f952-20261123/upstream/src'));cmd[cmd.index('-o')+1]=str(b/'upstream'/('%03d.o'%idx))
 with (b/('retry%d.log'%idx)).open('w') as log:subprocess.run(cmd,cwd=build,stdout=log,stderr=log,check=True)
cmd=json.loads((b.parent/'depth-audit/commands.json').read_text())[0];cmd.insert(1,'-I'+str(b/'src'));cmd[cmd.index('-o')+1]=str(b/'rasterizer.o')
with (b/'rasterizer.log').open('w') as f:subprocess.run(cmd,cwd=build,stdout=f,stderr=f,check=True)
results=json.loads((b/'provenance.json').read_text())
old=json.loads((b.parent/'t420/provenance.json').read_text());mp={r['output']:results[i]['output'] for i,r in enumerate(old)}
link=json.loads((b.parent/'depth-audit/commands.json').read_text())[1];link=[str(b/'rasterizer.o') if x.endswith('/depth-audit/rasterizer.o') else mp.get(x,x) for x in link];link[link.index('-o')+1]=str(b/'replay');(b/'link.json').write_text(json.dumps(link))
with (b/'link.log').open('w') as f:subprocess.run(link,cwd=build,stdout=f,stderr=f,check=True)
print('LINK PASS',flush=True)
