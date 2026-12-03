"""Persistent sequential T2693 gates and eight-pair batch; stop on any error."""
from pathlib import Path
import subprocess,sys,os
D=Path(__file__).resolve().parent;R=Path('V:/masseffect/me1-sw2/out/t2693-final');R.mkdir(exist_ok=True)
os.environ['T1966_DEADLINE_EPOCH']=str(__import__('time').time()+4*3600)
steps=[('verify',[sys.executable,D/'verify-base.py']),('compose',['wsl','-d','Ubuntu','--','python3','/mnt/v/masseffect/wt-e1-plan-runtime/scripts/t2693/compose.py']),('prepare',[sys.executable,D/'prepare-runs.py']),('qemu',['wsl','-d','Ubuntu','--','python3','/mnt/v/masseffect/wt-e1-plan-runtime/scripts/t2693/qemu.py']),('pairs',[sys.executable,D/'run.py']),('local',[sys.executable,D/'local.py']),('finish',[sys.executable,D/'finish.py'])]
for name,cmd in steps:
 print('START',name,flush=True)
 with (R/('batch-'+name+'.log')).open('w')as f:subprocess.run(list(map(str,cmd)),check=True,stdout=f,stderr=subprocess.STDOUT)
 print('DONE',name,flush=True)
