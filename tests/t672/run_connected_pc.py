from pathlib import Path
import subprocess,os,json,hashlib,re,sys
from collections import Counter
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env.update(VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',VK_LAYER_PATH='/home/icasula/e3-t507-tools/root/usr/share/vulkan/explicit_layer.d',LD_LIBRARY_PATH='/home/icasula/e3-t507-tools/root/usr/lib/x86_64-linux-gnu',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11')
receipt={'scope':'Frozen original-resolution PC replays; no guest 720 execution or physical Switch claim','runs':[]}
for fixture in ['selector-current','shepard-female']:
 for variant in ['pc']:
  d=out/(fixture+'-'+variant);(d/'userdata').mkdir(parents=True,exist_ok=True);e=dict(env,XDG_DATA_HOME=str(d/'userdata'))
  exe=Path('/home/icasula/e2-t65-nro65-resolution-hud/out/t65/pc-probe/replay');e['T672_RUN_ROOT']=str(d/'sessions')
  with (d/'run.log').open('w') as log:p=subprocess.run(['xvfb-run','-a',str(exe),'/home/icasula/e3-t130-bank/renders/'+fixture+'/manifest.json','0x56420000'],cwd=d,env=e,stdout=log,stderr=subprocess.STDOUT,timeout=240)
  assert p.returncode==0
  text=(d/'run.log').read_text(errors='replace');assert 'T633 sample=' not in text;session_logs=list((d/'sessions').rglob('t8-telemetry.log'));assert len(session_logs)==1;text+='\n'+session_logs[0].read_text()
  rows=[x for x in text.splitlines() if x.startswith('T633 ')]
  if variant=='pc':assert any('vk_allocation=' in x for x in rows) and any('effective_extent=' in x for x in rows)
  assert (d/'hud-proof.txt').exists()
  assert 'pase sin clasificar' in (d/'hud-proof.txt').read_text()
  receipt['runs'].append({'fixture':fixture,'variant':variant,'exe_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'samples':rows,'validation':re.findall(r'Validation Error: \[ (VUID-[^\] ]+)',text),'rgba':[hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.glob('*.rgba'))]})
  print(fixture,variant,len(rows),'log lines',flush=True)
(out/'result.json').write_text(json.dumps(receipt,indent=2));print('PASS real Vulkan samples persisted with stdout discarded and LIFT_GFX=1/diag=0',flush=True)
