"""Read-only hash guard for preserved T3216 and T3217 artifacts."""
from pathlib import Path
import hashlib,json,sys
R=Path('/mnt/v/masseffect/me1-sw2/out');O=R/'t3237';O.mkdir(exist_ok=True);target=O/'preserved-inputs.json';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files={str(p):sha(p)for task in ['t3216','t3217','t3231']for p in sorted((R/task).rglob('*'))if p.is_file()}
if '--after'in sys.argv:
 before=json.loads(target.read_text());changed=[p for p,h in before.items()if files.get(p)!=h];assert not changed,changed;(O/'preserved-check.json').write_text(json.dumps(dict(status='PASS',checked_files=len(before),new_files=len(set(files)-set(before)),changed_or_missing=changed),indent=2));print('PASS preserved artifacts',len(before))
else:target.write_text(json.dumps(files,indent=2));print('Snapshot preserved artifacts',len(files))
