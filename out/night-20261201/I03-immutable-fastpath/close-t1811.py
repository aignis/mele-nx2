from pathlib import Path
import json,hashlib,shutil,datetime
D=Path(__file__).resolve().parent
v=json.loads((D/'verification.json').read_text());identity=json.loads((D/'repository-identity.json').read_text());identity['explanation']='Link frozen exact I02 with immutable probe and index export in two objects; no checkout rebuild or ref synchronization';(D/'repository-identity.json').write_text(json.dumps(identity,indent=2));v['integration_reference']=identity;s=json.loads((D/'startup-dossier.json').read_text())
for row in s['tls']:
 assert row['content_equal']
 a,b=row['parent_header'],row['candidate_header']
 assert (a[1],a[2],a[5],a[8])==(b[1],b[2],b[5],b[8])
s['TLS_check']='PASS: exact initialized bytes, NOBITS sizes, flags and alignment match I02; no TLS allocation change'
v['checks']['TLS_payload_sizes_flags_alignment']='PASS_EXACT_I02'
v['checks']['DMB_diagnostic_sampling_preserved']='Frozen two-object logical delta; see preflight incremental-expectations.json and hash-bound producer banks'
(D/'startup-dossier.json').write_text(json.dumps(s,indent=2))
v['startup_dossier_sha256']=hashlib.sha256((D/'startup-dossier.json').read_bytes()).hexdigest()
(D/'verification.json').write_text(json.dumps(v,indent=2))
(D/'closure-t1811.json').write_text(json.dumps(dict(task='T1811',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),verification_sha256=hashlib.sha256((D/'verification.json').read_bytes()).hexdigest(),free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},commands=['python3 compose-t1811.py','python3 finalize-t1811.py','python3 providers-t1811.py','python3 close-t1811.py','python3 publish-t1811.py'],pending=['Independent final review and ISA; no FTP']),indent=2));print('I02_READY_FOR_PARALLEL_REVIEW_ISA')
