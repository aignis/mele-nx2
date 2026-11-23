from pathlib import Path
import json,hashlib,shutil,time
root=Path.home()/'e3-t5-f952-20261123';m=json.loads((root/'capture/manifest.json').read_text());source=Path(m['capture']);target=root/'capture/flip_2268.me1cap';assert not target.exists()
start=time.monotonic();shutil.copyfile(source,target)
h=hashlib.sha256()
with target.open('rb') as f:
 for b in iter(lambda:f.read(8<<20),b''):h.update(b)
assert h.hexdigest()==m['sha256'];m['original_capture']=str(source);m['capture']=str(target)
(root/'capture/manifest-ext4.json').write_text(json.dumps(m,indent=2));(root/'capture/copy-result.json').write_text(json.dumps(dict(source=str(source),destination=str(target),bytes=target.stat().st_size,sha256=h.hexdigest(),elapsed=time.monotonic()-start),indent=2));print('verified',flush=True)
