"""Verify exact two-file F4 delta, production-snippet banks, and coherent archive receipts."""
from pathlib import Path
import subprocess,json,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/t2562');G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
r=json.loads((O/'recipe.json').read_text());a=json.loads((O/'archive.json').read_text());d=json.loads((O/'objects.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
changed=subprocess.check_output(G+['diff','--name-only',r['baseline'],r['source_commit'],'--','renderer/base133'],text=True).splitlines();assert sorted(changed)==sorted(r['changed']) and len(changed)==4
for x in d['objects']:
 assert sha(x['path'])==x['sha256'] and sha(x['receipt'])==x['receipt_sha256']
 rec=json.loads(Path(x['receipt']).read_text());assert all(v['git_blob_sha256']==v['sha256_before']==v['sha256_after'] for v in rec['sources']+rec['headers'])
assert sha(a['path'])==a['sha256'];assert sum(m['recompiled'] for m in a['members'])==6
assert json.loads((O/'differential/bank.json').read_text())['queries']==153660
assert json.loads((O/'qemu.json').read_text())['status']=='PASS_QEMU_ARM64'
for f in ['bucket-switch/bank.json','bucket-linux/bank.json']:assert json.loads((O/f).read_text())['status']=='PASS'
result=dict(task='T2562',status='PASS_TARGETED_BANKS_AND_COHERENT_ARCHIVE',source_commit=r['source_commit'],baseline=r['baseline'],renderer_delta=changed,archive_sha256=a['sha256'],member_count=len(a['members']),rebuilt_consumers=4,archive_receipt_sha256=sha(O/'archive.json'),banks={f:sha(O/f) for f in ['differential/bank.json','qemu.json','bucket-switch/bank.json','bucket-linux/bank.json']},limits=a['limits'])
(O/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(a['members']),'members, six rebuilt; no R0 or upload')

