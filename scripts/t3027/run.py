"""Reproduce T3027 sequentially without any rebuild or link."""
from pathlib import Path
import subprocess,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3027';O.mkdir(exist_ok=True)
audit=R/'out/133-savedata-names-isa/audit.py';assert hashlib.sha256(audit.read_bytes()).hexdigest()=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
subprocess.run(['python3',str(audit),str(R/'out/t3024/switch-nx2.elf'),str(O/'full-final.json')],check=True)
for name in ['audit.py','finish.py']:subprocess.run(['python3',str(W/'scripts/t3027'/name)],check=True)
