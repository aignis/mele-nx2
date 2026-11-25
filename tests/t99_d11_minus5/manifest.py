from pathlib import Path
import json,hashlib,sys
roots=[Path('/home/icasula/e3-t99-bank'),Path('/home/icasula/e3-t99-d13')];records=[]
for root in roots:
 for p in sorted(root.rglob('*.log')):
  records.append(dict(path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()))
for p in [roots[0]/'commands.json',roots[0]/'replay']:
 records.append(dict(path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()))
Path(sys.argv[1]).write_text(json.dumps(dict(external_evidence=records,QEMU_used=False),indent=2)+'\n')
