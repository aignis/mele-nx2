"""Base gate for D3: require E2's accepted composition before starting Thor runs."""
import argparse,json,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('contract',type=Path);a=p.parse_args();d=json.loads(a.contract.read_text())
assert d['base']=='F4-V1+T2592', 'D3 must use decision835 base'
assert d['accepted_runtime_commit'] and d['e2_receipt'], 'Need E2 composition identity'
assert d['thor_scope_v1']=='renderer_not_linked', 'Explicitly account for V1 in Thor CPU bank'
assert d['runtime_delta']=='T2592', 'No R3 or unrelated runtime delta permitted'
for key in ['baseline_elf','baseline_manifest','shim_libc_object','shim_libm_object','e2_receipt']:
 row=d[key];path=Path(row['path']);assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256'],key
assert d['source_object_link_verified'], 'Do not infer accepted base from filenames'
print('PASS accepted-base identity; proceed to same-layout OFF/ON composition')
