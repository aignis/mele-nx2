"""Incremental only: three changed objects plus target binding/guards; baseline ISA inherited by hash."""
from pathlib import Path
import subprocess,sys
D=Path(__file__).resolve().parent;O=Path('/mnt/v/masseffect/me1-sw2/out/t2301-registry-diagnostic')
for script,args in [('candidate',[]),('guards',['--verification',str(O/'verification.json'),'--elf',str(O/'F2-hilos-registro-ME1-nx2.elf'),'--nro',str(O/'F2-hilos-registro-ME1.nro')]),('audit_delta',[]),('publish',[])]:subprocess.run([sys.executable,str(D/(script+'.py')),*args],check=True)
