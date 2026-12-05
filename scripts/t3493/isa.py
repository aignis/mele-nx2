from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3493';audit=R/'out/133-savedata-names-isa/audit.py'
assert hashlib.sha256(audit.read_bytes()).hexdigest()=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
rows=[json.loads((O/'objects.json').read_text())]+json.loads((O/'closure.json').read_text())
for row in rows:
 out=O/(row['member']+'.isa.json');p=subprocess.run(['python3',str(audit),row['path'],str(out)],capture_output=True,text=True);assert p.returncode==0,p.stderr
 d=json.loads(out.read_text());assert not d['prohibited'] and not d['observed_sme_sve'];print('ISA PASS',row['member'])
