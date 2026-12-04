"""Prepare eight serial restored pairs after correctness gates; never overwrite attempts."""
from pathlib import Path
import json,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2847';src=R/'out/t2825/pair-run-0-off'
for n in ['directed.json','composition.json','domain.json']:assert json.loads((O/n).read_text())['status']=='PASS'
old=json.loads((src/'thor-manifest.json').read_text())['binary']['sha256']
for i in range(16):
 mode='on' if i%2 else 'off';d=O/f'pair-run-{i}-{mode}';d.mkdir(exist_ok=True);ctrl=O/mode;assert not (d/'monitor.started').exists()
 for n in ['save-inventory.json','heap-test.json','task-test.json']:shutil.copyfile(src/n,d/n)
 for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(ctrl/n,d/n)
 h=json.loads((d/'thor-manifest.json').read_text())['binary']['sha256']
 for n in ['launch.py','run.py','collect.py','measure.py','analyze.py']:
  text=(src/n).read_text().replace('t2825/pair-run-0-off','t2847/'+d.name).replace(old,h)
  assert 'T2825 60min bound' not in text
  (d/n).write_text(text)
print('PREPARED_8_PAIRS')
