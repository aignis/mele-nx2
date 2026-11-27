"""Run two controls first; explicit cases permit later hit/reject at the same probe."""
from pathlib import Path
import os,sys,subprocess,json,hashlib
exe=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=False)
manifest=Path('/home/icasula/e3-t5-f952-20261123/generic-1686-v1/manifest.json')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
env=os.environ.copy()
for k in list(env):
 if k.startswith(('ME1_','T8_','T235_','T413_','LP_','VK_')) or k=='LD_PRELOAD':env.pop(k)
env.update(VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',ME1_FPS_HUD='0')
receipt={'binary':str(exe),'sha256':sha(exe),'manifest':str(manifest),'manifest_sha256':sha(manifest),'runs':[],'scope':'Diagnostic blocking GPU readbacks, mip zero/all layers, bounded buffer descriptors; no acceptance tolerance'}
for case in (sys.argv[3:] or ['baseline']):
 for repeat in [1,2]:
  d=out/(case+'-'+str(repeat));d.mkdir();(d/'userdata').mkdir()
  e=dict(env,ME1_T8_CACHE_DIR=str(d/'cache'),XDG_DATA_HOME=str(d/'userdata'),T235_TRACE_DIR=str(d/'trace'))
  if case!='baseline':e['ME1_T8_SHADER_PACKAGE']='/home/icasula/e3-t593-trace-cases/package-'+('valid' if case=='hit' else 'reject')
  with (d/'run.log').open('w') as f:p=subprocess.run(['xvfb-run','-a',str(exe),str(manifest),'0x56420000'],cwd=d,env=e,stdout=f,stderr=f,timeout=600)
  log=(d/'run.log').read_text(errors='replace')
  receipt['runs'].append({'case':case,'repeat':repeat,'rc':p.returncode,'translations':log.count('T235_TRANSLATE'),'images':[{ 'path':str(x),'bytes':x.stat().st_size,'sha256':sha(x)} for x in sorted(d.glob('*.rgba'))]})
  (out/'result.json').write_text(json.dumps(receipt,indent=2))
  print(receipt['runs'][-1],flush=True)
  assert p.returncode==0
