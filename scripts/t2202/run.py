"""Read-only F2a ISA gate; requires the retained F1 and F2a artifacts."""
from pathlib import Path
import subprocess, sys
D=Path(__file__).resolve().parent
O=Path('/mnt/v/masseffect/me1-sw2/out/t2191-f2a')
for script,args in [('candidate',[]),('scan',['--verification',str(O/'verification.json'),'--elf',str(O/'F2a-21-22-ME1-nx2.elf'),'--nro',str(O/'F2a-21-22-ME1.nro')]),('publish',[])]:
    subprocess.run([sys.executable,str(D/(script+'.py')),*args],check=True)
