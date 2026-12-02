"""Wait for typed restoration before starting the stationary protocol."""
from pathlib import Path
import subprocess,sys,time,json,re
R=Path('V:/masseffect/me1-sw2');O=R/'out'/sys.argv[1];adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';reader=(R/'out/t2021-f0/game-attempt.launched').read_text().strip()+'/semantic-reader'
def shell(s):return subprocess.run([adb,'-s','ff1a3e43','shell',s],capture_output=True,text=True,timeout=30)
for i in range(60):
 if (O/'game-attempt.launched').exists():
  remote=(O/'game-attempt.launched').read_text().strip();p=shell('cat '+remote+'/guest.pid');log=shell('head -c 10000 '+remote+'/startup.log');base=re.search(r'HOST_ARENA_MAP rc=0 base=(0x[0-9a-f]+)',log.stdout)
  if p.stdout.strip().isdigit() and base:
   x=shell(reader+' '+p.stdout.strip()+' '+base.group(1));(O/'readiness-last.json').write_text(json.dumps(dict(rc=x.returncode,stdout=x.stdout,stderr=x.stderr)))
   if x.returncode==0:
    print('READY',flush=True)
    q=subprocess.run([sys.executable,str(Path(__file__).with_name('measure_f1.py')),sys.argv[1],'sample'],stdout=(O/'measure.stdout').open('w'),stderr=(O/'measure.stderr').open('w'));sys.exit(q.returncode)
 time.sleep(5)
raise RuntimeError('No typed restoration in 300s; stop and investigate')
