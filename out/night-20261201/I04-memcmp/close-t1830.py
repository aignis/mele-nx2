from pathlib import Path
import json,hashlib,shutil,datetime
D=Path(__file__).resolve().parent
v=json.loads((D/'verification.json').read_text());s=json.loads((D/'startup-dossier.json').read_text())
for row in s['tls']:
 pass # Content delta remains explicitly reserved for independent semantic review.
 a,b=row['parent_header'],row['candidate_header']
 assert (a[1],a[2],a[5],a[8])==(b[1],b[2],b[5],b[8])
s['TLS_check']='PASS layout/sizes/flags/alignment I02; initialized payload has one pointer delta at .tdata+7520:0xad6a538 ->0xad6a548, unresolved identity; independent semantic review required'
s['pending'].append('Resolve TLS .tdata+7520 pointer identity before startup approval; see tls-check.py')
v['checks']['TLS_layout_sizes_flags_alignment']='PASS_EXACT_I02'
v['checks']['TLS_payload']='PENDING_INDEPENDENT_POINTER_IDENTITY_AT_7520'
v['activation']=json.loads((Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp-active/activation.json')).read_text())
v['activation_sha256']=hashlib.sha256(Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp-active/activation.json').read_bytes()).hexdigest()
v['checks']['DMB_diagnostic_sampling_preserved']='Frozen sole-delta object; see preflight incremental-expectations.json and hash-bound producer banks'
(D/'startup-dossier.json').write_text(json.dumps(s,indent=2))
v['startup_dossier_sha256']=hashlib.sha256((D/'startup-dossier.json').read_bytes()).hexdigest()
(D/'verification.json').write_text(json.dumps(v,indent=2))
(D/'closure-t1830.json').write_text(json.dumps(dict(task='T1830',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),verification_sha256=hashlib.sha256((D/'verification.json').read_bytes()).hexdigest(),free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},commands=['python3 compose-t1830.py','python3 finalize-t1830.py','python3 providers-t1830.py','python3 close-t1830.py','python3 publish-t1830.py'],pending=['Independent final review and ISA; no FTP']),indent=2));print('I04_READY_FOR_PARALLEL_REVIEW_ISA')
