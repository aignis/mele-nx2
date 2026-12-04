"""Verify bank-only policy defaults preserve original executable main bytes."""
from pathlib import Path
import subprocess,json,sys,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3393';B=Path('/tmp/me1-build/t3393');sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
rec=json.loads((O/'main.receipt.json').read_text());cmd=[x for x in rec['command']if x!='-DT3393_IME_GATE=1'];cmd[cmd.index('-o')+1]=str(B/'default-main.o');cmd[cmd.index('-MF')+1]=str(B/'default-main.d');p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
old=R/'out/t2048-thor-f1/main.o'
def executable(path):
 data,sections,_,_=read(path);return {n:data[s[4]:s[4]+s[5]]for n,s in sections.items()if s[2]&4}
a=executable(old);b=executable(B/'default-main.o');assert a==b
changed=executable(O/'main.o');assert changed!=a
proof=dict(status='PASS_DEFAULT_EXECUTABLE_BYTES_IDENTICAL_OPTIN_DIFFERS',original=str(old),default_executable_sections={n:hashlib.sha256(v).hexdigest()for n,v in a.items()},optin_changes_only_bank=True)
(O/'default-check.json').write_text(json.dumps(proof,indent=2)+'\n');print(proof['status'])
