"""Publish the exact artifact-selection interface for E2; no NRO composition here."""
from pathlib import Path
import subprocess,hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3537'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
obj=json.loads((O/'objects.json').read_text());assert sha(obj['path'])==obj['sha256'];assert sha(obj['receipt'])==obj['receipt_sha256'];assert sha(obj['archive'])==obj['archive_sha256'];test=json.loads((O/'directed.json').read_text());assert test['single_delta'] and test['synchronization_pass'] is False
r=json.loads((R/'out/t3264/link-selection.json').read_text());oldarchive=r['archive']['archive'];assert r['archive']['archive_sha256']==obj['baseline_archive_sha256']
def replace_archive(x):
 if isinstance(x,str):return obj['archive'] if x==oldarchive else x
 if isinstance(x,list):return [replace_archive(v)for v in x]
 if isinstance(x,dict):return {replace_archive(k):replace_archive(v)for k,v in x.items()}
 return x
r=replace_archive(r)
# Preserve selected OFF/autonomous runtime bytes; only library path and its digest change.
for group,rows in r['selected'].items():
 if obj['archive'] in rows:rows[obj['archive']]=obj['archive_sha256']
r['archive']={'archive':obj['archive'],'archive_sha256':obj['archive_sha256'],'backend':obj,'status':'EXPERIMENTAL_KNOWN_ASC_RISK_ACCEPTED_NO_SYNC_PASS'}
r['source_manifests'].append('out/t3537/objects.json');(O/'link-selection.json').write_text(json.dumps(r,indent=2))
audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c';p=subprocess.run(['python3',str(audit),obj['path'],str(O/'backend.cpp.o.isa.json')],capture_output=True,text=True);(O/'isa.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;isa=json.loads((O/'backend.cpp.o.isa.json').read_text());assert not isa['prohibited'] and not isa['observed_sme_sve']
# All compile flags preserve control identity macro. Do not equate it with actual candidate source identity.
d=dict(task='T3537',status='READY_FOR_E2_SEPARATE_EXPERIMENTAL_NRO_COMPOSITION',source_commit=obj['source_commit'],baseline='F4-V1+T2592 T3264',baseline_selection='out/t3264/link-selection.json',baseline_selection_sha256=sha(R/'out/t3264/link-selection.json'),archive=obj['archive'],archive_sha256=obj['archive_sha256'],objects=[obj],selection=str(O/'link-selection.json'),selection_sha256=sha(O/'link-selection.json'),directed_tests=str(O/'directed.json'),directed_tests_sha256=sha(O/'directed.json'),incremental_object_isa='PASS; final linked ISA still required',header_layout_delta=False,consumers='No shared-header or layout delta versus selected F4. Rebuild backend only; every other archive member retained byte-for-byte, source-to-object provenance not re-accredited.',accepted_risk='#882/P52: own-ticket does not close pending ASC producer/callback source writes; experimental, no synchronization PASS. T3519/T3522 counterexample retained.',must_remain_separate=['Do not overwrite or rebuild three current NRO deliveries','Use F4 selected OFF/autonomous objects, not Blackbox variants','Compose isolated NRO in integration/me1; final check_nro, ISA and unique review','100 s autonomous timer, visible progress, data saved, automatic launcher return; check retained selected contracts at final link','Compare physically with F4 in ms/publication; no credited saving or rendered-frame/FPS claim'],compiled_nro=False,physical_pass=False)
(O/'delivery.json').write_text(json.dumps(d,indent=2));print(d['status']);print(obj['sha256']);print(obj['archive_sha256'])
