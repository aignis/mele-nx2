from pathlib import Path
import subprocess,sys
O=Path(__file__).resolve().parent.parent;T=O/'tests'
for name,args in [('run.py',[]),('pilot.py',[]),('pilot.py',['--profile']),('pilot.py',['--production-contract']),('metadata-proof.py',[]),('off-proof.py',[]),('switch-build.py',[]),('final-check.py',[])]:subprocess.run([sys.executable,str(T/name),*args],check=True)
