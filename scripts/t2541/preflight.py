"""Read-only Thor perf preflight, without installation or permission changes."""
from pathlib import Path
import subprocess,json,datetime
O=Path('V:/masseffect/me1-sw2/out/t2541-thor-perf');O.mkdir(exist_ok=True)
ADB='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';S='ff1a3e43'
commands=[['devices','-l'],['-s',S,'shell','uname -a; id; getprop ro.product.model; command -v perf; command -v simpleperf; cat /proc/sys/kernel/perf_event_paranoid; ps -A -o PID,NAME,ARGS | grep -E "lift-host|thor.elf"'],['-s',S,'shell','perf stat -e task-clock -- sleep 1'],['-s',S,'shell','simpleperf stat -e task-clock --duration 1']]
rows=[]
for cmd in commands:
 try:
  p=subprocess.run([ADB,*cmd],capture_output=True,text=True,timeout=20);row=dict(command=[ADB,*cmd],returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)
 except Exception as e:row=dict(command=[ADB,*cmd],error=repr(e))
 rows.append(row)
(O/'preflight.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=rows),indent=2))
for x in rows:print(json.dumps(x))
