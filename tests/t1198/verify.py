from pathlib import Path
import argparse,json,hashlib
p=argparse.ArgumentParser();p.add_argument('package',type=Path);a=p.parse_args();w=a.package;j=json.loads((w/'receipt.json').read_text())
for name,expected in j['artifacts'].items():assert hashlib.sha256((w/name).read_bytes()).hexdigest()==expected,name
r=json.loads((w/'analysis.json').read_text());assert r['guest_function']=='0x6da570'
for run in r['runs']:
 assert not run['unpaired_enters'] and not run['unpaired_leaves'];assert not run['faults'];assert run['positive_range_consistency']
assert r['runs'][-1]['positive_records']>0
print('PASS',j['commit'],len(j['artifacts']),'artifacts; diagnostic only; no wait/response change')
