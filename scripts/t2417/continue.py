"""Continue only the already running clean attempt, then native gates and OFF/ON."""
from pathlib import Path
import time,subprocess,sys,json
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2417')
while not (O/'clean/result.json').exists():time.sleep(1)
assert json.loads((O/'clean/result.json').read_text())['failure'] is None
subprocess.run([sys.executable,str(W/'scripts/t2417/negative.py')],check=True)
for v in ['off','on']:
 print('START_VARIANT',v,flush=True)
 subprocess.run([sys.executable,str(O/v/'run.py')],check=False)
 assert (O/v/'result.json').exists(),v+' must preserve result; no automatic retry'
subprocess.run([sys.executable,str(W/'scripts/t2417/finalize.py')],check=True)
