"""PC-only draw/stencil probe on the frozen T106 replay used by T130.
Usage: python3 tests/t409_shepard_pc/probe.py --out /home/icasula/e3-t409-run --scene female --mode normal
Use a fresh --out for each run; --mode no-depth / no-stencil are diagnostic controls.
No Switch sources, guest capture, or production renderer files are modified.
"""
from pathlib import Path
import argparse,subprocess,hashlib,json,os
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--out',type=Path,required=True)
ap.add_argument('--scene',choices=['female','male'],default='female')
ap.add_argument('--mode',choices=['normal','no-depth','no-stencil'],default='normal')
a=ap.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
base=Path('/home/icasula/e3-t106-final');here=Path(__file__).resolve().parent
source=base/'rasterizer.cpp'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='c3e0b128d7d7a07539fda089044d7d77582ff364f8c7a3c22ecf2369f228c9f2'
(out/'rasterizer.cpp').write_bytes(source.read_bytes())
subprocess.run(['patch','--batch',str(out/'rasterizer.cpp'),str(here/'rasterizer.patch')],check=True,stdout=subprocess.DEVNULL)
commands=json.loads((base/'commands.json').read_text());compile=commands[0]
compile=[str(out/'rasterizer.cpp') if x==str(source) else str(out/'rasterizer.o') if x==str(base/'rasterizer.o') else x for x in compile]
link=[str(out/'rasterizer.o') if x==str(base/'rasterizer.o') else x for x in commands[-1]]
link[link.index('-o')+1]=str(out/'replay')
(out/'commands.json').write_text(json.dumps([compile,link],indent=2))
for label,cmd in [('compile',compile),('link',link)]:
 with (out/(label+'.log')).open('w') as f:subprocess.run(cmd,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f,check=True)
run=out/'run';run.mkdir();(run/'userdata').mkdir()
scene='shepard-female' if a.scene=='female' else 'selector-current'
manifest=Path('/home/icasula/e3-t130-bank/renders')/scene/'manifest.json'
env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(run/'userdata'))
if a.mode!='normal':env['T409_'+a.mode.upper().replace('-','_')]='1'
cmd=['xvfb-run','-a',str(out/'replay'),str(manifest),'0x56420000']
with (run/'run.log').open('w') as f:r=subprocess.run(cmd,cwd=run,env=env,stdout=f,stderr=f,timeout=300)
assert r.returncode==0
raw=(run/'present-0.rgba').read_bytes();ref=(manifest.parent/'present-0.rgba').read_bytes()
result=dict(scene=a.scene,mode=a.mode,command=cmd,binary_sha256=hashlib.sha256((out/'replay').read_bytes()).hexdigest(),rgba_sha256=hashlib.sha256(raw).hexdigest(),matches_reference=raw==ref)
if a.mode=='normal':assert raw==ref,'Probe must preserve full RGBA'
(run/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
