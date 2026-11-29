import hashlib,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t993')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=json.loads((W/'analysis.json').read_text())
assert len(a['profiles'])==4 and [r['variant'] for r in a['profiles']]==list('ABBA')
assert not a['selection'] and not a['identical_work_certified']
expected={'A':'0e7dca8415217dc57cbdb586d5305af8f49c4468a915880f23a08419eb747a29','B':'38c17e9dbbeea11ff3e5856485a4541a0ba80e500396fe4eab777e48505c030f'}
for r in a['profiles']:
 c=W/r['run'];e=json.loads((c/'execution.json').read_text())
 assert e['binary_sha256']==expected[r['variant']]
 assert sha(c/'device/startup.log')==json.loads((c/'result.json').read_text())['log_sha256']
 assert r['gate'] and r['samples_lost']==0 and r['cpu_seconds']>0
 assert r['async_flip_counters']['submits']==120
 assert sum(t['samples'] for t in r['threads'])==r['samples_within_boundaries']
 for t in r['threads']:assert sum(t['exclusive_category_samples'].values())==t['samples']
 for p,h in json.loads((c/'acquisition-sha256.json').read_text()).items():assert sha(c/p)==h,p
changed=subprocess.check_output(['git','diff','4e550e25','--name-only','HEAD'],cwd=R,text=True).splitlines()
assert all(p.startswith('tests/t993/') for p in changed),changed
print('PASS: four gates, identities, unchanged ELF pins, signatures and sample partitions; acquisitions sealed')
