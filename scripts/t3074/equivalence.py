"""Bind successful focused math/cache executions; keep unrelated harness failures explicit."""
from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3074/equivalence';S=O/'prepared/source';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for n in ['native-libm','qemu-libm','qemu-cache-off','qemu-cache-on']:
 t=(O/(n+'.log')).read_text()
 if 'libm' in n:assert '0 failures' in t and 'PASS' in t
 else:assert '184 exact pairs' in t and 'PASS' in t
identity=json.loads((O/'source-identity.json').read_text());assert all(sha(S/x['path'])==x['sha256'] for x in identity['sources'])
prior=R/'out/t2592-07/receipt.json';old=json.loads(prior.read_text());assert old['status']=='PASS'
# Full old reentry is retained as historical evidence, not asserted as newly executed.
receipt=dict(status='PASS_FOCUSED_MATH_CACHE',scope='378 native and QEMU math checks; 184 QEMU cache exact OFF/ON pairs each',commit=identity['commit'],sources=identity['sources'],historical_reentry=dict(receipt_sha256=sha(prior),source_commit=old['commit'],rerun_pass=False),extra_reentry_failures=['Current integration harness dropped frozen-context adapters: compile error missing profiler.h and thread helpers.','Original harness with current contract: TLS lift_quota_left mismatch. No successful new reentry claimed.'],artifacts={str(x.relative_to(O)):sha(x) for x in O.rglob('*') if x.is_file()},limits=['Focused equivalence only; unrelated whole-runtime reentry harness did not compile.','Bench boundary providers; no Thor or Switch performance claim. Selected Thor ELF exactly equals original T2592 ELF.'])
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print(receipt['status'],flush=True)
