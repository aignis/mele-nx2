"""Check CPU units, summary/delta consistency and the closed F1 execution gate offline."""
from pathlib import Path
import sys,json,math,hashlib
R=Path(sys.argv[1]);hashes={}
for v in ['f0','f1a']:
 o=R/f'out/t2021-{v}';p=o/'results.json';hashes[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest();r=json.loads(p.read_text())
 for w in r['windows']:
  for t in w['threads'].values():assert math.isclose(t['cpu_percent'],t['cpu_ms_frame']*w['flips']/w['seconds']/10,rel_tol=1e-10)
  assert math.isclose(sum(w['cpu_ms_frame'].values()),sum(t['cpu_ms_frame'] for t in w['threads'].values()),rel_tol=1e-10)
 assert len(r['windows'])==3 and all(w['seconds']>=60 for w in r['windows'])
r=json.loads((R/'out/t2044-thor-interpretation/interpretation.json').read_text());a,b,c=r['cumulative'];assert a['mean']>0 and b['mean']>0;assert math.isclose(b['delta_f0_percent'],100*(b['mean']/a['mean']-1));assert c['mean'] is None
cfg=json.loads(Path(__file__).with_name('f1-pending.json').read_text());assert cfg['execute'] is False and cfg['state']=='WAIT_VALID_E2_PACKAGE';assert cfg['frozen']['windows']==3 and cfg['frozen']['sample_event']=='cpu-clock:u'
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==s for p,s in hashes.items())
(R/'out/t2044-thor-interpretation/test.json').write_text(json.dumps(dict(status='PASS_OFFLINE',checks=['CPU ms/frame to one-core percent invariant','group totals','three windows >=60s','cumulative deltas','closed F1 execution gate','inputs unchanged'],input_sha256=hashes),indent=2)+'\n');print('PASS_OFFLINE: units, totals, timing, deltas, execution gate; no guest run')
