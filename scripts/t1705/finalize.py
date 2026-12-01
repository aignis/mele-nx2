from pathlib import Path
import json,subprocess,datetime,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/128d-crash-ab-upload';ftp=json.loads((O/'ftp-receipt.json').read_text());assert ftp['complete'];assert len(ftp['files'])==2
for x in ftp['files']:assert x['published'] and x['remote_size']==x['bytes']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=dict(task='T1705 (subida A/B)',status='DELIVERED_SIZE_VERIFIED',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),identity_precheck=json.loads((O/'identity-precheck.json').read_text()),ftp=ftp,ftp_receipt_sha256=sha(O/'ftp-receipt.json'),global_provenance='NOT_ACCREDITED',physical_validation=False,method='tools/sw2_ftp put-batch; one connection; paced commands; SIZE temporary before atomic rename; no RETR',git=dict(branch='entrega/t1705-upload-ab',commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
(O/'delivery-receipt.json').write_text(json.dumps(r,indent=2)+'\n');print('DELIVERED_SIZE_VERIFIED')
