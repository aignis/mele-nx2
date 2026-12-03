"""Read existing approvals only; no test execution or network operations."""
import hashlib,json,subprocess
from pathlib import Path
P=Path('V:/masseffect/me1-sw2');O=P/'out/t2770';r=json.loads((P/'out/t2766/receipt.json').read_text())
assert r==json.loads(subprocess.check_output(['git','show','integration/me1:metadata/tasks/T2766/receipt.json'],cwd=P))
assert r['eligible_for_upload'] and r['status']=='ELIGIBLE_DIAGNOSTIC_DELIVERY'
subprocess.run(['git','merge-base','--is-ancestor',r['integration_commit'],'integration/me1'],cwd=P,check=True)
for b in r['integration_blob_bindings']:assert hashlib.sha256(subprocess.check_output(['git','show',r['integration_commit']+':'+b['path']],cwd=P)).hexdigest()==b['sha256']
for name,a in r['artifacts'].items():
 p=P/'out/t2766'/name;assert p.stat().st_size==a['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==a['sha256']
for k in ('qemu','review','isa'):
 a=r['gates'][k];p=Path(a['path'].replace('/mnt/v/','V:/'));assert hashlib.sha256(p.read_bytes()).hexdigest()==a['sha256']
q=json.loads((P/'out/t2766/qemu.json').read_text());v=json.loads((P/'out/t2766/review.json').read_text());isa=json.loads((P/'out/t2766/isa/receipt.json').read_text())
assert q['status']=='PASS' and v['status']=='APPROVED_LIMITED_VISIBLE_CORRECTION' and isa['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED'
assert r['gates']['link']==r['gates']['check_nro']=='PASS'
(O/'preflight.json').write_text(json.dumps(dict(task='T2770',source_receipt='out/t2766/receipt.json',source_receipt_sha256=hashlib.sha256((P/'out/t2766/receipt.json').read_bytes()).hexdigest(),integration_commit=r['integration_commit'],approved_nro=r['artifacts']['T2766-calibration-visible.nro'],checks=['integration metadata receipt identical','9 compiled source/header bindings match declared integration commit (ancestor of current integration)','3 final artifact hashes/sizes match','existing QEMU/limited-review/ISA hashes and statuses match','final link/check_nro PASS; preliminary verification.json superseded by finalized receipt/review'],limits=r['limits'],network_connections=0,banks_repeated=False),indent=2)+'\n')
print('PASS existing receipts and provenance only; no new approvals, no bank repetition')
