"""Run the same retained-save protocol twice, differing only ME1_LIGHT_GNM.

Reuses the validated F1 readiness, sample, and stop scripts. All game processes
are bounded and stopped before proceeding to the next arm.
"""
from pathlib import Path
import datetime
import json
import os
import subprocess
import sys
import time

R=Path('V:/masseffect/me1-sw2')
S=Path(__file__).resolve().parent
validated=S.parent/'t2049'
adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
for setting in ['off','on']:
 name='t2087-thor-'+setting
 O=R/'out'/name
 env=os.environ.copy();env.update(T1984_PACKAGE=name,T2087_LIGHT='1' if setting=='on' else '0',T1966_DEADLINE_EPOCH=str(int(time.time()+1200)))
 launcher=subprocess.Popen([sys.executable,str(S/'launch.py')],env=env,stdout=(O/'launch.stdout').open('w'),stderr=(O/'launch.stderr').open('w'))
 try:
  subprocess.run([sys.executable,str(validated/'ready_f1.py'),name],check=True,
                 stdout=(O/'pipeline.stdout').open('w'),stderr=(O/'pipeline.stderr').open('w'))
  remote=(O/'game-attempt.launched').read_text().strip()
  p=subprocess.run([adb,'-s','ff1a3e43','shell','simpleperf report -i '+remote+'/cpu.perf --sort tid,symbol --percent-limit 0 --raw-period -n'],capture_output=True,text=True,timeout=60)
  assert p.returncode==0,p.stderr
  (O/'perf-raw.txt').write_text(p.stdout)
  subprocess.run([sys.executable,str(validated/'analyze_f1.py'),str(O)],check=True)
  (O/'measurement-complete.json').write_text(json.dumps(dict(setting=setting,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))+'\n')
 finally:
  if (O/'game-attempt.launched').exists():
   subprocess.run([sys.executable,str(validated/'stop_f1.py'),name],check=True)
  launcher.wait(timeout=60)
 print('ARM_COMPLETE',setting,flush=True)
