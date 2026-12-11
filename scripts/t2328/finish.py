"""Wait for the Thor-only offline gate, then run one typed THOR-2 attempt."""
from pathlib import Path
import subprocess,time,json,sys
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2328-af-variant')
while not (O/'thor-manifest.json').exists():time.sleep(2)
for name in ['prepare_thor.py','run.py','compare.py']:
 print('START',name,flush=True)
 subprocess.run([sys.executable,str(W/'scripts/t2328'/name)],check=True)
 print('PASS',name,flush=True)
while not (O/'emission-comparison.json').exists():time.sleep(2)
subprocess.run(['wsl','-d','Ubuntu','--','python3','/mnt/v/masseffect/wt-e1-plan-runtime/scripts/t2328/package.py'],check=True)
print('THOR_AND_MANIFEST_COMPLETE',flush=True)
