"""Package only the accredited delta members; no replacement of the full renderer archive."""
from pathlib import Path
import hashlib,json,subprocess
O=Path('/mnt/v/masseffect/me1-sw2/out/t2263-bindings');d=json.loads((O/'objects.json').read_text());archive=O/'libvideocore-t2263-delta.a';ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert len(d['objects'])==4
for x in d['objects']:assert sha(x['path'])==x['sha256']
subprocess.run([ar,'rcs',str(archive),*[x['path'] for x in d['objects']]],check=True)
members=subprocess.check_output([ar,'t',str(archive)],text=True).splitlines();assert members==[x['unit'] for x in d['objects']]
for x in d['objects']:assert hashlib.sha256(subprocess.check_output([ar,'p',str(archive),x['unit']])).hexdigest()==x['sha256']
(O/'archive.json').write_text(json.dumps(dict(path=str(archive),sha256=sha(archive),members=members,partial_delta_only=True,member_hashes_verified=True),indent=2)+'\n');print('PASS four-member delta archive')
