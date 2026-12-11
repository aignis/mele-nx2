"""Run only the validated E2 F1 bank, preserve data and stop after bounded observations."""
from pathlib import Path
import subprocess,sys,json,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2049-f1';S=Path(__file__).parent;adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
def run(script,*args):subprocess.run([sys.executable,str(S/script),*args],check=True)
try:
 run('ready_f1.py','t2049-f1')
 remote=(O/'game-attempt.launched').read_text().strip()
 p=subprocess.run([adb,'-s','ff1a3e43','shell','simpleperf report -i '+remote+'/cpu.perf --sort tid,symbol --percent-limit 0 --raw-period -n'],capture_output=True,text=True,timeout=60);assert p.returncode==0,p.stderr;(O/'perf-raw.txt').write_text(p.stdout)
 run('analyze_f1.py',str(O));run('tops_f1.py',str(O));run('extra_f1.py','t2049-f1')
 (O/'pipeline-measured').write_text('three windows and both profiles measured; extra control complete\n')
finally:
 if (O/'game-attempt.launched').exists():run('stop_f1.py','t2049-f1')
