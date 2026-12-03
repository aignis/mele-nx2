"""Prepare 16 isolated runs from the validated T2625 restoration/measurement path."""
from pathlib import Path
import json,shutil,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2631';T=R/'out/t2625-math/pair-run-0-off'
recipe=json.loads((R/'out/t2629/measurement-recipe.json').read_text())
for i in range(16):
 mode='off' if i%2==0 else 'on';name=f't2631/pair-run-{i}-{mode}';d=R/'out'/name;d.mkdir(exist_ok=False)
 for n in ['save-inventory.json','heap-test.json','task-test.json','analyze.py']:
  shutil.copyfile(T/n,d/n)
 for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(O/mode/n,d/n)
 digest=recipe['binaries'][mode]['sha256'];assert hashlib.sha256(Path(recipe['binaries'][mode]['path']).read_bytes()).hexdigest()==digest
 for n in ['launch.py','run.py','collect.py','measure.py']:
  s=(T/n).read_text().replace('t2625-math/pair-run-0-off',name)
  if n=='launch.py':s=s.replace('260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2',digest)
  if n=='measure.py':
   # Log GPU clocks as well where this Thor exposes them; retain unknown otherwise.
   s=s.replace("for p in /sys/class/thermal/thermal_zone*;", "for p in /sys/class/kgsl/kgsl-3d0/gpuclk /sys/class/devfreq/*/cur_freq; do test ! -r $p || { echo GPU_DEVFREQ:$p; cat $p; }; done; for p in /sys/class/thermal/thermal_zone*;")
  (d/n).write_text(s)
print('PREPARED 16 runs; no device access')
