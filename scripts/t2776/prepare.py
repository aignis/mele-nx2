"""Local CP delivery preflight. Never connects or promotes a pending receipt."""
import hashlib,json,subprocess
from pathlib import Path
P=Path('V:/masseffect/me1-sw2');O=P/'out/t2776'
raw=subprocess.check_output(['git','show','integration/me1:metadata/tasks/T2775/receipt.json'],cwd=P);r=json.loads(raw)
p=P/'out/t2760-final/T2760-CP-visible.nro';assert p.stat().st_size==122699832 and hashlib.sha256(p.read_bytes()).hexdigest()=='b9bfef7e0ce0d30be037f290450b5911a5b5fc0d1b57e7b7de0dea6f0a5dd277'
for gate in ('qemu','isa'):
 g=r['gates'][gate];assert hashlib.sha256(Path(g['path'].replace('/mnt/v/','V:/')).read_bytes()).hexdigest()==g['sha256']
blocked=[]
if not r.get('eligible_for_upload'):blocked.append('metadata/tasks/T2775/receipt.json eligible_for_upload=false; status='+r['status']+'; final receipt must bind existing T2774 review and declare eligibility')
coexist=r['configuration'].get('marker_coexistence',{})
if not coexist.get('allowed'):
 blocked.append('T2775 requires calibration inactive; await approved symmetric marker-reader evidence')
else:
 evidence=P/coexist['evidence'];assert hashlib.sha256(evidence.read_bytes()).hexdigest()==coexist['sha256']
 for candidate in json.loads(evidence.read_text())['candidates']:
  for item in candidate['files']:
   data=Path(item['path']).read_bytes();assert hashlib.sha256(data).hexdigest()==item['sha256']
   assert candidate['own_marker'].encode() in data and candidate['ignored_other_marker'].encode() not in data

report=dict(task='T2776',status='LOCAL_PREFLIGHT_PASSED' if not blocked else 'BLOCKED',receipt_sha256=hashlib.sha256(raw).hexdigest(),integration_at_check=subprocess.check_output(['git','rev-parse','integration/me1'],cwd=P).decode().strip(),nro_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size,blocked=blocked,remote_modified=False,banks_repeated=False)
(O/'preflight.json').write_text(json.dumps(report,indent=2)+'\n')
s=Path('V:/masseffect/me1-sw2/out/t2749/session.json');j=json.loads(s.read_text());j['cp_candidate']=report;j['pending_candidates']=[dict(candidate='CP T2760 final',eligible=False,evidence='out/t2776/preflight.json',blocked=blocked)];s.write_text(json.dumps(j,indent=2)+'\n')
print('BLOCKED' if blocked else 'PASS_LOCAL_EXISTING_RECEIPTS',*blocked,sep='\n')
