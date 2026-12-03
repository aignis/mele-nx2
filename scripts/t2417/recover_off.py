"""Preserve OFF observer-error attempt, correct reader symbols, then one separately named attempt."""
from pathlib import Path
import json,sys,subprocess
from symbols import resolve
R=Path('V:/masseffect/me1-sw2/out/t2417');O=R/'off-measured';O.mkdir(exist_ok=True)
assert not (O/'game-attempt.launched').exists(),'Collect original attempt; do not relaunch'
f=json.loads((R/'off/result.json').read_text());assert f['failure'] and 'measure.py' in f['failure']
for n in ['thor-manifest.json','save-inventory.json','heap-test.json','task-test.json','input-identity.json','launch.py','run.py','collect.py']:
 (O/n).write_text((R/'off'/n).read_text().replace('t2417/off','t2417/off-measured'))
m=json.loads((O/'thor-manifest.json').read_text());resolve(Path(m['binary']['path'].replace('/mnt/v/','V:/')),O)
subprocess.run([sys.executable,str(O/'run.py')],check=True)
