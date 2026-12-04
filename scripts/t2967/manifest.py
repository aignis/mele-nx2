"""Bind prepared binaries and corrected-adapter T2958 evidence for pairs.py."""
import argparse,json,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);p.add_argument('quota_receipt',type=Path);p.add_argument('manifest',type=Path);a=p.parse_args();r=json.loads(a.receipt.read_text());q=json.loads(a.quota_receipt.read_text());assert r['adapter_commit'] and r['adapter_commit']==q['adapter_commit'] and q['status'].startswith('PASS') and q['budget_interface']
m=json.loads((Path(__file__).parent/'invocation.json').read_text())['protocol'];m.update(receipt=str(a.receipt),quota_receipt=str(a.quota_receipt),quota_receipt_sha256=hashlib.sha256(a.quota_receipt.read_bytes()).hexdigest())
for mode,x in r['binaries'].items():m[mode]=dict(x,binary=x['binary'].replace('/mnt/v/','V:/'))
a.manifest.write_text(json.dumps(m,indent=2)+'\n')
