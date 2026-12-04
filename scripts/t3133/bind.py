"""Bind bank production bytes to the selected T3103 compiler receipts and NRO."""
from pathlib import Path
import json,hashlib,sys
R=Path('/mnt/v/masseffect/me1-sw2');O=Path(sys.argv[1]) if len(sys.argv)>1 else R/'out/t3133';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
bank=json.loads((O/'receipt.json').read_text());objects=json.loads((R/'out/t3103-build/objects.json').read_text());identity=json.loads((R/'out/t3103/identity.json').read_text());bindings=[]
for src in bank['sources']:
 matches=[]
 for row in objects['objects']:
  assert sha(Path(row['path']))==row['sha256'] and sha(Path(row['receipt']))==row['receipt_sha256']
  rec=json.loads(Path(row['receipt']).read_text())
  for x in rec['sources']+rec['headers']:
   if x['git_path']==src['path']:
    assert src['sha256']==x['sha256_before']==x['sha256_after']==x['git_blob_sha256'];matches.append(dict(object=row['member'],sha256=row['sha256'],receipt_sha256=row['receipt_sha256']))
 assert matches,src
 bindings.append(dict(source=src,producer_matches=matches))
final=json.loads((R/'out/t3103/receipt.json').read_text())
for name,row in final['artifacts'].items():assert sha(R/'out/t3103'/name)==row['sha256']
assert bank['nro_sha256']==final['artifacts']['T3103-mark-capture.nro']['sha256']
assert json.loads((R/'out/t2701/receipt.json').read_text())['nro_sha256']==sha(R/'out/t2643/F4-V1-T2592-ME1.nro')
bank['production_source_object_bindings']=bindings;bank['nro_receipt_sha256']=sha(R/'out/t3103/receipt.json');bank['physical_control_is_F4_T2592']=True
bank['simulation'].append('Overlay compiled with __SWITCH__ and a minimal SDK declaration shim; fsdevCommitDevice stub returns success; system sampling/pacing discarded, not exercised. Session exit uses real lift_session_end; controller +=- exit dispatch not executed.')
(O/'receipt.json').write_text(json.dumps(bank,indent=2));print('PASS frozen producer source/header receipts and exact final NRO; physical control F4/T2592 verified')

