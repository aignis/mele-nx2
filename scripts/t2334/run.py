"""Incremental only: the changed AF corpus plus target binding/guards; baseline ISA inherited by hash."""
from pathlib import Path
import subprocess,sys
D=Path(__file__).resolve().parent;O=Path('/mnt/v/masseffect/me1-sw2/out/t2330-af')
for script,args in [('candidate',[]),('guards',['--verification',str(O/'verification.json'),'--elf',str(O/'F3-AF-ME1-nx2.elf'),'--nro',str(O/'F3-AF-ME1.nro')]),('audit_delta',[]),('publish',[])]:subprocess.run([sys.executable,str(D/(script+'.py')),*args],check=True)
