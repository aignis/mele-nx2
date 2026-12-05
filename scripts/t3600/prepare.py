import json,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3597';O=R/'out/t3600';O.mkdir(exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
n=C/'T3597-CP-BLACKBOX-MUTEX-ME1.nro';assert sha(n)=='72951d9a747cff27cf7de5e93616888f827370821ac8265adef0fd6015e4f1ba' and n.stat().st_size==137343032
m=json.loads((C/'review-isa-inputs.json').read_text())
for f in m['files']:assert sha(f['path'])==f['sha256']
r=dict(task='T3600',candidate_task='T3597',composition_commit='e30df36b5793b83e8d494f855b4957e0e5284492',nro=str(n),bytes=n.stat().st_size,sha256=sha(n),build=n.read_bytes()[64:80].hex(),run=None,review='PENDING',ISA='PENDING',delivery_enabled=False,FTP=False,evidence=m['files'],selection=str(C/'link-selection.json'),configuration='CP overlay 55093066 and autonomous coordinator; Blackbox archive; mutex observer with Result and abort preserved',directed_tests='T3592 reused by verified hashes, not rerun',reader=dict(script='scripts/t3299/read.py',sha256=sha(Path(__file__).resolve().parents[2]/'scripts/t3299/read.py'),command='python3 scripts/t3600/read_future.py FUTURE_SPEC.json OUTPUT.json',spec_origin='Create from future verified originals only; no previous physical spec reused',required=['Actual build/run from collected originals matching this NRO','Actual MARK timestamp, generation, phase and epoch','Actual collected session/overlay/joint/frame/tickets/segments paths','Renderer/image witnesses with original hashes and immutable identity','Collection manifest with verified original sizes/hashes'],coverage='Require full reader eligibility; missing originals or identity remain failures, never filled from previous runs'))
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS pending receipt',r['build'])
