"""One unsampled control window plus independent 1Hz wait-state observations."""
import sys,time,subprocess,json
from pathlib import Path
import measure_f1 as measure
O=measure.O;p=measure.pid;r=measure.remote
script='i=0; while [ "$i" -lt 60 ]; do echo OBS; cat /proc/'+str(p)+'/task/'+str(p)+'/stat /proc/'+str(p)+'/task/'+str(p)+'/schedstat /proc/'+str(p)+'/task/'+str(p)+'/wchan /proc/'+str(p)+'/task/'+str(p)+'/syscall; echo; i=$((i+1)); sleep 1; done'
a=measure.snapshot('unsampled-start')
wait=subprocess.Popen([measure.adb,'-s','ff1a3e43','shell',script],stdout=(O/'wait-observations.txt').open('w'),stderr=(O/'wait-observations.stderr').open('w'))
time.sleep(60);b=measure.snapshot('unsampled-end');wait.wait(timeout=10)
import analyze_f1 as analyze
(O/'unsampled-result.json').write_text(json.dumps(analyze.delta(a,b),indent=2)+'\n')
print('CONTROL_MEASURED',flush=True)
