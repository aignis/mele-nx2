"""Read future original evidence only; SPEC must be built after verified collection."""
import sys,json,hashlib,importlib.util
from pathlib import Path
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2')
r=json.loads((R/'out/t3600/receipt.json').read_text());s=json.loads(Path(sys.argv[1]).read_text())
assert s['build']==r['build'] and s['nro_sha256']==r['sha256'] and s['nro']==r['nro']
assert isinstance(s['run'],str) and len(s['run'])==32 and int(s['run'],16)>0
assert s['marker']['timestamp_ns']>0 and s['generation']>0 and s['phase']=='joint'
with Path(s['nro']).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==r['sha256']
p=W/'scripts/t3299/read.py'
with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==r['reader']['sha256']
spec=importlib.util.spec_from_file_location('joint_future',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
Path(sys.argv[2]).write_text(json.dumps(m.read(s),indent=2)+'\n')
