from pathlib import Path
import json,subprocess,datetime,hashlib,shutil
O=Path('V:/masseffect/me1-sw2/out/135-cached-upload-upload');ftp=json.loads((O/'ftp-receipt.json').read_text());assert ftp['complete'];assert len(ftp['files'])==1
x=ftp['files'][0];assert x['published'] and x['remote_size']==x['bytes']==189648952
r=json.loads((O/'identity-precheck.json').read_text());r.update(status='DELIVERED_SIZE_VERIFIED',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),ftp=ftp,ftp_receipt_sha256=hashlib.sha256((O/'ftp-receipt.json').read_bytes()).hexdigest(),method='tools/sw2_ftp put-batch; one connection, paced commands, SIZE before atomic rename; no RETR',git=dict(branch='entrega/t1709-upload135',commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
r['disk']={drive:shutil.disk_usage(drive+':/').free for drive in ['C','V']}
(O/'delivery-receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'],x['remote'],x['remote_size'])
