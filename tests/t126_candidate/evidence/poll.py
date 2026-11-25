from pathlib import Path
import time,json,sys
out=Path('/home/icasula/e1-t126-validation')
if len(sys.argv)>1:time.sleep(float(sys.argv[1]))
for name in ['driver-error.json','delivery.json']:
 f=out/name
 if f.exists():print(name,f.read_text(),flush=True)
print('LOCK',Path('/home/icasula/qemu-bank.lock').read_text())
lines=(out/'runner.log').read_text().splitlines();print('LAST',lines[-1][:600] if lines else 'startup')
print('RESULTS',[(json.loads(p.read_text())['seed'],json.loads(p.read_text())['status']) for p in sorted((out/'five-seeds').glob('*/result.json'))])
