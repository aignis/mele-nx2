from pathlib import Path
import os, subprocess, re, json
bank=Path('/home/icasula/e1-t427-pc-bank/t512')
results={}
for variant in ['before','after']:
 d=bank/('detile-'+variant);d.mkdir(exist_ok=True);(d/'userdata').mkdir(exist_ok=True)
 env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',VK_LAYER_PATH='/home/icasula/e3-t507-tools/root/usr/share/vulkan/explicit_layer.d',LD_LIBRARY_PATH='/home/icasula/e3-t507-tools/root/usr/lib/x86_64-linux-gnu',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(d/'userdata'))
 with (d/'run.log').open('w') as f:
  p=subprocess.run(['xvfb-run','-a',str(bank/'after'/('detile-'+variant)),str(d)],env=env,cwd=d,stdout=f,stderr=f,timeout=240)
 assert p.returncode==0,(variant,p.returncode)
 text=(d/'run.log').read_text();results[variant]=[int(x) for x in re.findall(r'DETILE .*?ns=(\d+)',text)]
 print(variant,len(results[variant]),sum(results[variant]),flush=True)
assert len(results['before'])==len(results['after'])==20
for i in range(20):
 a=(bank/'detile-before'/f'case-{i}.bin').read_bytes();b=(bank/'detile-after'/f'case-{i}.bin').read_bytes()
 assert a==b,(i,sum(x!=y for x,y in zip(a,b)))
 print('case',i,'bytes',len(a),'diff',0,'speedup',round(results['before'][i]/results['after'][i],3),flush=True)
from collections import Counter
counts={v:Counter(re.findall(r'Validation Error: \[ (VUID-[^\] ]+)',(bank/('detile-'+v)/'run.log').read_text())) for v in ['before','after']}
assert not (counts['after']-counts['before']), counts
print('new VUIDs',dict(counts['after']-counts['before']))
(bank/'detile-results.json').write_text(json.dumps(results,indent=2))
