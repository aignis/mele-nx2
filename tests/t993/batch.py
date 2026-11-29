import json,subprocess,time
from pathlib import Path
R=Path(__file__).resolve().parents[2]
p=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t993/plan.json').read_text())
for name,v in p['runs']:
 time.sleep(10)
 subprocess.run(['python3',str(R/'tests/t993/run.py'),'--attempt',name,'--variant',v,'--seconds','60'],check=True)
 subprocess.run(['python3',str(R/'tests/t993/report.py'),name],check=True)
