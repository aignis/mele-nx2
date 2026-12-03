"""Compile unchanged T2472 Switch object gate on the clean T2592 port."""
from pathlib import Path
import subprocess
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2747/switch');O.mkdir(exist_ok=True)
s=(W/'scripts/t2472/build.py').read_text().replace("O=R/'out/t2472'","O=R/'out/t2747/switch'").replace('/tmp/me1-build/t2472-switch','/tmp/me1-build/t2747-switch').replace('e1/t2472-semaphore-condvars','e1/t2747-semaphore-id').replace("('baseline','756caf45')","('baseline','3b45eac5')")
p=O/'build.py';p.write_text(s);exec(compile(s,str(p),'exec'),dict(__file__=str(p)))
