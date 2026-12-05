import json,hashlib,copy
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3595';O.mkdir(exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
C=R/'out/t3591';m=C/'review-isa-inputs.json';original=m.read_bytes();(O/'original-review-isa-inputs.json').write_bytes(original)
x=json.loads(original);x['files']=[f for f in x['files'] if Path(f['path'])!=m]
for f in x['files']:assert sha(f['path'])==f['sha256']
x.update(task='T3595',candidate_task='T3591',review='PASS_PER_ORCHESTRATOR_T3595_T3593',ISA='PASS_T3594',delivery_enabled=True)
save(O/'review-isa-inputs.json',x)
n=C/'T3591-BLACKBOX-MUTEX-ME1.nro';assert sha(n)=='43698ca648fbc8d4f02045452577add26802d2f18c518694b145a811123fb5a9'
v=R/'out/t3594/verdict.json';isa=json.loads(v.read_text());assert isa['nro_sha256']==sha(n) and isa['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA'
for p in isa['proofs']:assert sha(p['report'])==p['sha256']
save(O/'receipt.json',dict(task='T3595',nro=str(n),bytes=n.stat().st_size,sha256=sha(n),composition_commit='e381513a2d933a340a1d2fc9ec20b0c6d1ee9af6',review=dict(status='PASS',task='T3593',authority='Orchestrator instruction T3595; no disk verdict supplied'),ISA=dict(status='PASS',task='T3594',commit='bd0fd3c5e80de0a7f995f08c57a050c9df3f3f21',path=str(v),sha256=sha(v)),manifest=dict(path=str(O/'review-isa-inputs.json'),sha256=sha(O/'review-isa-inputs.json')),original_manifest_sha256=hashlib.sha256(original).hexdigest(),delivery_enabled=True,FTP=False,candidate_unchanged=True,configuration='Blackbox; CP OFF with cfg absent; corrected clock; autonomous 100 s/progress/exit; mutex Result and abort preserved'))
s=json.loads((C/'link-selection.json').read_text())
for p,h in s['selected']['switch'].items():assert sha(p)==h
save(O/'cp-base-selection.json',s)
save(O/'cp-composition-plan.json',dict(task='T3595',status='PREPARED_WAITING_E3_T3592_OBJECTS',execute_enabled=False,base_selection=str(O/'cp-base-selection.json'),base_selection_sha256=sha(O/'cp-base-selection.json'),base_nro=str(n),base_sha256=sha(n),object_provider='E3/T3592',required_handoff=['Exact Git commit and object paths/SHA256','Compile receipts binding sources and headers to Git blobs and selected objects','Explicit replacement/addition list and capture ABI header compatibility'],retained=['Blackbox renderer/archive','lift_mutex_failure.o 67fdafa8a47713af3f5adca818bd6298142f08eda8927cdc7942c24364f8e8d8','--wrap=svcArbitrateLock','Result return and svcBreak abort'],steps=['Validate T3592 receipts and frozen source/header hashes; reject undeclared ABI drift','Apply only declared CP replacements to cp-base-selection; retain every other hash and wrap flag','Use capture overlay from T3592, never performance overlay as capture implementation','Redirect ELF/map outputs to fresh numbered task directory; refuse overwrite; clean run-link','Patch replay libgcc; elf2nro with inherited NACP; check_nro; compare linked mutex call edges','Publish delta and final external-only manifest for review and incremental ISA'],capture_requirements=['Coordinator starts after MARK','Persistent identity through writer closure','Common clock','First error retained in full'],FTP=False))
print('PASS receipt and external manifest; CP PREPARED ONLY')
