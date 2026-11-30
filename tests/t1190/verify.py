from pathlib import Path
import argparse,json,hashlib,re
p=argparse.ArgumentParser();p.add_argument('package',type=Path);a=p.parse_args();O=a.package.resolve();r=json.loads((O/'receipt.json').read_text())
for n,v in r['artifacts'].items():
 f=O/n;assert f.is_file() and f.stat().st_size==v['bytes'] and hashlib.sha256(f.read_bytes()).hexdigest()==v['sha256'],n
assert r['region']['instructions']==110
assert len({v['digest']for v in r['validation'].values()})==1
assert r['portable_asan_ubsan']['sequential_digest']==r['validation']['qemu']['digest']
assert json.loads((O/'overlay/overlay.json').read_text())['status']=='APPLY_CHECK_AND_ROUNDTRIP_PASS'
print('PASS',r['commit'],len(r['artifacts']),'artifacts')
