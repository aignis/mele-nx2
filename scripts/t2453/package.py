"""Prepare E1 launcher copies; does not execute them or access a device."""
from pathlib import Path
import json,shutil,hashlib
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2453';G=O/'game';G.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=json.loads((O/'verification.json').read_text());assert v['status']=='PASS_PREPARATION_QEMU_NOT_GAME'
for task in ['t2450','t2453']:
 dest=O/'tools'/task;dest.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(W/('scripts/'+task+'/monitor.py'),dest/'monitor.py')
base=R/'out/t2438-thor2/candidate';m=json.loads((O/'thor-manifest.json').read_text())
for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(O/n,G/n)
for n in ['save-inventory.json','heap-test.json','task-test.json']:shutil.copyfile(base/n,G/n)
for n in ['launch','run','collect']:
 s=(base/(n+'.py')).read_text().replace('t2438-thor2/candidate','t2453/game')
 if n=='launch':
  s=s.replace('260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2',m['binary']['sha256'])
  s=s.replace("env=dict(prior['environment']);", "env=dict(prior['environment']);env.update(ME1_RING_WITNESS='1',ME1_ACTIVE_ARM=remote+'/t2453.arm');")
 if n=='run':
  start=s.index(" subprocess.run([sys.executable,str(O/'measure.py')")
  end=s.index('except Exception as error:',start)
  s=s[:start]+" subprocess.run([sys.executable,"+repr(str(O/'tools/t2453/monitor.py'))+"],check=True)\n"+s[end:]
 compile(s,str(G/(n+'.py')),'exec');(G/(n+'.py')).write_text(s)
print('PREPARED_NOT_EXECUTED',G/'run.py')
