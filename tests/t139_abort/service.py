from pathlib import Path
import time,sys,subprocess,json,os
root=Path(__file__).resolve().parents[2];done=Path('/home/icasula/e1-t139-service-result.json')
if '--keepalive' in sys.argv:
 while not done.exists():time.sleep(5)
else:
 with Path('/home/icasula/e1-t139-corrected101-runner.log').open('w') as log:r=subprocess.run(['python3','-u','-B',str(root/'tests/t139_abort/run_101.py')],stdout=log,stderr=subprocess.STDOUT)
 done.write_text(json.dumps(dict(returncode=r.returncode)))
