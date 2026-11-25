from pathlib import Path
import subprocess,json,time,os
R=Path(__file__).resolve().parents[2];O=R/'out/t141';O.mkdir(exist_ok=True)
p=subprocess.Popen(['systemd-run','--user','--wait','--unit=e2-t141-bank','--property=WorkingDirectory='+str(R),'/usr/bin/python3','-u','-B',str(R/'tests/t141_resume_bank/service.py')],stdout=(O/'systemd-client.log').open('w'),stderr=subprocess.STDOUT)
while p.poll() is None:
 (O/'keepalive.json').write_text(json.dumps(dict(pid=os.getpid(),client=p.pid,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),heartbeat=time.time())))
 time.sleep(5)
(O/'keepalive-exit.json').write_text(json.dumps(dict(returncode=p.returncode,time=time.time())))
