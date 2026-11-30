"""Run only after native measurements, to avoid concurrent measurement load."""
from pathlib import Path
import json,os,subprocess,time,signal
R=Path(__file__).resolve().parents[3];O=R/'out/t1086/exact84';W=Path('/mnt/v/masseffect/me1-sw2/out/t1086/exact84')
env=json.loads((W/'preregistration.json').read_text())['environment'];env.update(PATH=os.environ['PATH'],ME1_GUEST_IMAGE='/home/icasula/e2-integration-me1/out/t579-qemu/bench/guest_image.bin',ME1_GAME_ROOT='/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1')
# Resolve existing resources from the native control adapter manifest/tree; refuse missing resources.
import sys
if not Path(env['ME1_GUEST_IMAGE']).is_file() or not Path(env['ME1_GAME_ROOT']).is_dir():
 print('RESOURCE_PATHS_REQUIRED',env['ME1_GUEST_IMAGE'],env['ME1_GAME_ROOT']);sys.exit(2)
results=[]
for variant in ['control','candidate']:
 d=O/('qemu-'+variant);d.mkdir(exist_ok=False);log=d/'startup.log'
 with log.open('w') as f:
  p=subprocess.Popen(['qemu-aarch64-static',str(O/('lift-host-'+variant))],cwd=d,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
  deadline=time.monotonic()+300;sealed=False
  while p.poll() is None and time.monotonic()<deadline:
   time.sleep(1);text=log.read_text(errors='replace')
   if 'T899_CAPTURE_SEALED' in text:sealed=True;break
  if p.poll() is None:os.killpg(p.pid,signal.SIGTERM)
  try:p.wait(timeout=10)
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
 text=log.read_text(errors='replace');marks=[l for l in text.splitlines() if l.startswith('T886_MAIN_PROGRESS ')]
 ok=sealed and any('flip=30 ' in l for l in marks) and any('flip=150 ' in l for l in marks) and not any(l.startswith(('HOST_BLOCK_FAULT','HOST_FAULT_','T899_CAPTURE_REJECT')) for l in text.splitlines())
 results.append(dict(variant=variant,pass_gate=ok,progress=marks,returncode=p.returncode));print(variant,ok,flush=True)
(W/'qemu-gates.json').write_text(json.dumps(results,indent=2));assert all(x['pass_gate'] for x in results)
