"""Restore retained auditor dependency only; never run ISA or overwrite differing files."""
from pathlib import Path
import hashlib
import argparse
p=argparse.ArgumentParser();p.add_argument('root',type=Path);a=p.parse_args()
s=Path(__file__).with_name('audit.py');b=s.read_bytes()
assert hashlib.sha256(b).hexdigest()=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
d=a.root/'out/133-savedata-names-isa/audit.py'
if d.exists():
    assert d.read_bytes()==b, 'Existing auditor differs; preserve it'
else:
    d.parent.mkdir(parents=True,exist_ok=True)
    with d.open('xb') as f:f.write(b)
print('Auditor dependency ready; no audit executed')
