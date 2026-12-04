"""Reproduce T3069 against the retained exact candidate without build or link."""
from pathlib import Path
import concurrent.futures,hashlib,json,subprocess,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3069'
audit=R/'out/133-savedata-names-isa/audit.py';assert hashlib.sha256(audit.read_bytes()).hexdigest()=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
commands=[['python3',str(W/'scripts/t3069/control.py')],['python3',str(W/'scripts/t3052/isa.py'),str(O/'manifest.json'),str(O/'incremental')],['python3',str(audit),str(R/'out/t3064/switch-nx2.elf'),str(O/'full-final.json')],['python3',str(W/'scripts/t3069/check.py')]]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for f in [pool.submit(subprocess.run,c,check=True) for c in commands]:f.result()
subprocess.run(['python3',str(W/'scripts/t3069/finish.py')],check=True)
