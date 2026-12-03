"""Offline preparation checks; never approves F4 or reads pending final artifacts."""
from pathlib import Path
import json,sys,ast,subprocess,hashlib,datetime
from common import certificates,classify,dispatch_gate,sha,load
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2437-f4-final-isa';F=O/'offline-reference-fixture';F.mkdir(parents=True,exist_ok=True)
for p in Path(__file__).parent.glob('*.py'):ast.parse(p.read_text(encoding='utf-8-sig'))
certs,proofs=certificates(R);audio=load(R/'out/t2423-audio-order/isa.json');assert audio['sha256'] in certs
assert classify('audio',audio['sha256'],set(),certs)=='CERTIFIED_OBJECT'
assert classify('old','same',{'same'},certs)=='BASELINE_IDENTICAL'
try:classify('changed','0'*64,set(),certs)
except AssertionError:pass
else:raise AssertionError('Changed input accepted without receipt')
try:dispatch_gate({},certs)
except AssertionError as e:assert 'PENDING_T2431_DISPATCH_549_551' in str(e)
else:raise AssertionError('Dispatch gap silently accepted')
for row in certs.values():assert sha(row['path'])==row['sha256']
# Exercise inherited relocation decoder on one small retained, already approved F3-AF/FP fixture.
# This is a preparation test, not a rescan or a final candidate audit.
reference=R/'out/t2413-fp-final-isa';bindings=load(reference/'changed-input-binding.json');row=min((x for x in bindings if x['linked_spans']),key=lambda x:sum(y['bytes'] for y in x['linked_spans']))
(F/'changed-input-binding.json').write_text(json.dumps([row],indent=2)+'\n')
c=dict(root=str(R),elf=str(R/'out/t2409-fp/switch-nx2.elf'),map=str(R/'out/t2409-fp/switch.map'),output=str(F))
(F/'config.json').write_text(json.dumps(c,indent=2)+'\n')
subprocess.run([sys.executable,str(Path(__file__).with_name('relocations.py')),'--config',str(F/'config.json')],check=True)
rr=load(F/'resolved-relocations.json');assert rr['status']=='PASS' and rr['relocations']>0
result=dict(task='T2437',status='PREPARED_OFFLINE_CHECKS_PASS_NOT_FINAL_APPROVAL',checks=['All Python sources parse','T2422 individual ISA receipts and T2423 override verified by SHA','Certified audio and identical baseline accepted','Unknown changed hash rejected','Dispatch549/551 fails closed','All retained object hashes still match','One small approved reference relocation/veneer fixture resolves'],certificate_count=len(certs),object_receipts=proofs,offline_reference_member=row['path'],offline_reference_relocations=rr['relocations'],offline_reference_veneers=rr['resolved_veneers'],dispatch_gap='PENDING_T2431_REVIEW_AND_TLS_RESOLUTION_ADAPTER',final_artifacts='NOT_READ_NOT_AVAILABLE_NO_APPROVAL',utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'preparation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
