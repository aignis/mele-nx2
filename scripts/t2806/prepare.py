"""Prepare comparable semaphore windows using exact existing collector scripts."""
from pathlib import Path
import json,shutil,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2806';src=R/'out/t2737/pair-run-0-off';old=json.loads((src/'thor-manifest.json').read_text())['binary']['sha256']
for i in range(16):
 mode='on' if i%2 else 'off';d=O/f'pair-run-{i}-{mode}';d.mkdir(exist_ok=False);rel='t2806/'+d.name
 for n in ['save-inventory.json','heap-test.json','task-test.json','analyze.py']:shutil.copyfile(src/n,d/n)
 for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(O/mode/n,d/n)
 h=json.loads((d/'thor-manifest.json').read_text())['binary']['sha256']
 for n in ['launch.py','run.py','collect.py','measure.py']:
  text=(src/n).read_text().replace('t2737/pair-run-0-off',rel).replace(old,h)
  assert 't2693_' not in text or n!='measure.py'
  (d/n).write_text(text)
print('PREPARED_BRIDGE_16_NO_PARITY_NO_SEMAPHORES')
