#!/usr/bin/env python3
"""Independent service driver: exact validated runner, evidence, own commit and push."""
from pathlib import Path
import subprocess,json,os,time,sys,traceback
ROOT=Path(__file__).resolve().parents[2]
OUT=Path('/home/icasula/e1-t126-validation')
def save(name,obj):
 p=OUT/name;tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(obj,indent=2)+'\n');tmp.replace(p)
if '--keepalive' in sys.argv:
 save('keepalive.json',dict(pid=os.getpid(),ppid=os.getppid(),purpose='Keep the WSL client open while the independent systemd bank service runs'))
 while not (OUT/'delivery.json').exists() and not (OUT/'driver-error.json').exists():time.sleep(5)
 raise SystemExit(0)
try:
 save('driver.json',dict(pid=os.getpid(),ppid=os.getppid(),boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),started_unix=time.time()))
 cmd=['python3','-u','-B',str(ROOT/'tests/t126_candidate/run_battery.py'),'--owner','E1 T100','--build','/home/icasula/e1-t100-host-build/build.json','--out',str(OUT/'five-seeds'),'--variant','T100-six-core','--seeds','101,202,303,404,505','--cpus','0,1,2,3,4,5','--native-threads','--budget','1800']
 save('launcher-command.json',cmd)
 with (OUT/'runner.log').open('w') as log:
  proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
  save('launcher-pids.json',dict(driver=os.getpid(),runner=proc.pid))
  while proc.poll() is None:
   save('monitor.json',dict(driver=os.getpid(),runner=proc.pid,observed_unix=time.time(),runner_alive=True))
   time.sleep(5)
 save('launcher-result.json',dict(returncode=proc.returncode))
 with (OUT/'finalize.log').open('w') as log:subprocess.run(['python3','-B',str(ROOT/'tests/t126_candidate/finalize.py')],stdout=log,stderr=subprocess.STDOUT,check=True)
 result=json.loads((ROOT/'tests/t126_candidate/evidence/result.json').read_text())
 with (OUT/'publication.log').open('w') as log:
  for cmd in [['git','-C',str(ROOT),'add','--','tests/t126_candidate'],['git','-C',str(ROOT),'commit','-m','T126 recover multicore battery with validated watchdog: '+result['status']],['git','-C',str(ROOT),'push','-u','origin','e1/t126-recover-t124']]:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
 sha=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
 save('delivery.json',dict(task='T126',commit=sha,branch='e1/t126-recover-t124',result=result,evidence=str(ROOT/'tests/t126_candidate/evidence'),E2_combined_ready=result['eligible_for_E2_combined']))
except BaseException:
 save('driver-error.json',dict(traceback=traceback.format_exc(),time=time.time()))
 raise
