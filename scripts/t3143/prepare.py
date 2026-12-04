"""Freeze exact physical F4/T2592 link inputs; read-only, no full recompilation."""
from pathlib import Path
import hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3143';O.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
I=R/'out/t2643/identity.json';b=json.loads(I.read_text());selected=b['selected']['switch'];receipt=json.loads((R/'out/t2643/receipt.json').read_text())
for p,h in selected.items():assert sha(p)==h,p
for name,row in receipt['artifacts'].items():assert sha(R/'out/t2643'/name)==row['sha256']
assert receipt['artifacts']['F4-V1-T2592-ME1.nro']['sha256']=='ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632'
(O/'control-inputs.json').write_text(json.dumps(dict(task='T3143',status='CONTROL_INPUTS_HASH_VERIFIED_WAIT_T3140',control='out/t2643/F4-V1-T2592-ME1.nro',control_sha256=receipt['artifacts']['F4-V1-T2592-ME1.nro']['sha256'],identity_sha256=sha(I),selected=selected,command=b['commands']['switch'],provenance='PARTIAL_DIAGNOSTIC; inherited inputs conserved by hash, source-object coverage incomplete',configuration='GFX_DIAG default OFF; no added probes or markers'),indent=2));print('PASS',len(selected),'control inputs and final control artifacts')
