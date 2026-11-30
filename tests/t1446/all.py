from pathlib import Path
import subprocess,os
T=Path(__file__).resolve().parent
for name in ['native.py','baseline.py','test.py','fast.py','continuity.py']:
 subprocess.run(['python3',str(T/name)],check=True)
env=os.environ.copy();env['LIFT_TERMINAL_SANITIZE']='1';env['ASAN_OPTIONS']='detect_leaks=1:abort_on_error=1';subprocess.run(['python3',str(T/'test.py')],check=True,env=env)
