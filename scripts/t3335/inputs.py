"""Append only the two T3334 input objects to T3331 hash cache. No link verdict."""
import json,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3335';O.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
cp=R/'out/t3331/input-cache.json';before=cp.read_bytes();cache=json.loads(before);original=dict(cache);selection=R/'out/t3334/objects.json';rows=json.loads(selection.read_text())['objects'];assert {r['member']for r in rows}=={'t3161_joint.o','r0v3_capture.o'}and len(rows)==2
auditor=R/'out/133-savedata-names-isa/audit.py';ah=sha(auditor);assert ah=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c';results=[]
for row in rows:
 h=row['sha256'];assert sha(row['path'])==h and sha(row['receipt'])==row['receipt_sha256'];receipt=json.loads(Path(row['receipt']).read_text());assert receipt['object']['sha256']==h
 reused=h in cache
 if reused:
  proof=cache[h];assert sha(proof['report'])==proof['report_sha256']and proof['auditor_sha256']==ah
 else:
  report=O/(h+'-input.json');p=subprocess.run(['python3',str(auditor),row['path'],str(report)],capture_output=True,text=True);report.with_suffix('.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
  r=json.loads(report.read_text());assert not r['prohibited']and not r['observed_sme_sve'];proof=dict(report=str(report),report_sha256=sha(report),decoded_words=r['decoded_words'],auditor_sha256=ah,receipt=row['receipt'],receipt_sha256=row['receipt_sha256']);cache[h]=proof
 assert sha(row['path'])==h and sha(row['receipt'])==row['receipt_sha256'];results.append(dict(member=row['member'],sha256=h,reused=reused,proof=proof));print('PASS INPUT',row['member'],h[:8],flush=True)
assert cp.read_bytes()==before,'cache modified concurrently'
assert all(cache[k]==v for k,v in original.items());assert set(cache)-set(original)<=set(r['sha256']for r in rows)
cp.write_text(json.dumps(cache,indent=2));(O/'inputs.json').write_text(json.dumps(dict(task='T3335',status='PASS_INPUT_ONLY_FINAL_ELF_REQUIRED',selection=str(selection),selection_sha256=sha(selection),cache=str(cp),cache_before_sha256=hashlib.sha256(before).hexdigest(),cache_after_sha256=sha(cp),objects=results,limits=['Only T3334 two input objects; no compilation, selection mutation, runtime review or NRO verdict.','T3329 remains pending final ELF/map/NRO; reuse proofs by exact hash and audit final linked bytes separately.']),indent=2))
