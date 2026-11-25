from pathlib import Path
import time,json,os
out=Path('/home/icasula/e1-t126-validation')
while True:
 for name in ['driver-error.json','delivery.json']:
  f=out/name
  if f.exists():print(name,f.read_text(),flush=True);raise SystemExit(1 if name=='driver-error.json' else 0)
 monitor=json.loads((out/'monitor.json').read_text())
 if not Path('/proc',str(monitor['driver'])).exists():print('T126_DRIVER_ABSENT',json.dumps(monitor),flush=True);raise SystemExit(2)
 lines=(out/'runner.log').read_text().splitlines();print('T126_PROGRESS',lines[-1] if lines else 'startup',flush=True)
 time.sleep(50)
