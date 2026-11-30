from pathlib import Path
import subprocess,json
R=Path('/home/icasula/e2-t1510-normandy');O=Path(__file__).resolve().parent;T=O/'tests';T.mkdir(exist_ok=True)
commands=[]
for name,source in [('energy','tests/t1350/energy.c'),('ui','tests/t1510/ui.c')]:
 for compiler,kind,flags in [('gcc','host',['-fsanitize=address,undefined']),('aarch64-linux-gnu-gcc','arm',['-static'])]:
  binary=T/(name+'-'+kind);c=[compiler,'-O2','-g','-Wall','-Wextra','-Werror','-I'+str(R/'tests/t1350/mock'),*flags,str(R/source),'-o',str(binary)];commands.append(c)
  with (T/(name+'-'+kind+'.log')).open('w') as f:
   subprocess.run(c,stdout=f,stderr=subprocess.STDOUT,check=True);subprocess.run(([str(binary)] if kind=='host' else ['qemu-aarch64-static','-cpu','cortex-a72',str(binary)]),stdout=f,stderr=subprocess.STDOUT,check=True)
  print(name,kind,'PASS',flush=True)
(O/'test-commands.json').write_text(json.dumps(commands,indent=2))
