"""Rebuild replay dependencies locally; requires the retained T5 f952 CI build and T420 bank.
Run: python3 tests/t420_depth_audit/rebuild_stubs.py
"""
from pathlib import Path
import hashlib,json,shlex,subprocess
project=Path(__file__).resolve().parents[2]
base=Path('/home/icasula/e3-t5-f952-20261123');build=base/'build'
bank=project/'bank';out=bank/'stubs';out.mkdir(exist_ok=True)
commands=json.loads((build/'compile_commands.json').read_text());receipts=[]
for name,relative in [('videoout','core/libraries/videoout/driver.cpp'),('memory','core/memory.cpp'),('readback','video_core/renderer_vulkan/vk_rasterizer.cpp')]:
 template=next(c for c in commands if c['file'].endswith('/src/'+relative))
 source=project/'tests/t8b_native/readback.cpp' if name=='readback' else base/'upstream/src'/relative
 cmd=[x.replace('\\"','"') for x in shlex.split(template['command'])]
 cmd[cmd.index('-o')+1]=str(out/(name+'.o'));cmd[cmd.index('-c')+1]=str(source)
 with (out/(name+'.log')).open('w') as log:subprocess.run(cmd,cwd=build,stdout=log,stderr=log,check=True)
 receipts.append(dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),object=str(out/(name+'.o')),command=cmd))
 print(name,'PASS',flush=True)
# Existing command inventory retains all upstream objects and libraries in the T5 CI build.
recipe=bank/'depth-audit/commands.json';cmds=json.loads(recipe.read_text());link=cmds[1]
for i,arg in enumerate(link):
 if 'e3-t62-bank-20261125c/native/' in arg and Path(arg).name in ['videoout.o','memory.o','readback.o']:link[i]=str(out/Path(arg).name)
missing=[arg for arg in link if arg.endswith(('.o','.a')) and not (Path(arg) if arg.startswith('/') else build/arg).exists()]
if missing:raise RuntimeError('Missing link inputs: '+repr(missing))
assert not any('e3-t62-bank' in arg for arg in link)
recipe.write_text(json.dumps(cmds,indent=2))
with (out/'link.log').open('w') as log:subprocess.run(link,cwd=build,stdout=log,stderr=log,check=True)
(out/'provenance.json').write_text(json.dumps(dict(compiles=receipts,link=link),indent=2))
print('LINK PASS',flush=True)
