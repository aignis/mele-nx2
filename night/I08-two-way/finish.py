from pathlib import Path
import subprocess
O=Path(__file__).resolve().parent
for n in ['finalize.py','bind.py','packed-gates.py','close.py','preconstructor.py','publication-proof.py','publication-final.py']:
 with (O/(n+'.log')).open('w') as f:subprocess.run(['python3',str(O/n)],stdout=f,stderr=subprocess.STDOUT,check=True)
 print(n,'PASS',flush=True)
