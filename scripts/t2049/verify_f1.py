"""Check completed stationary F1 artifacts and CPU units without running another guest."""
from pathlib import Path
import sys,json,hashlib,math
R=Path(sys.argv[1]);O=R/'out/t2049-f1';h=json.loads((R/'out/t2048-thor-f1/handoff.json').read_text());m=O/'manifest.json';assert hashlib.sha256(m.read_bytes()).hexdigest()==h['manifest_sha256']
r=json.loads((O/'results.json').read_text());assert len(r['windows'])==3
for w in r['windows']:
 assert w['seconds']>=60 and w['flips']>0
 for t in w['threads'].values():assert math.isclose(t['cpu_percent'],t['cpu_ms_frame']*w['flips']/w['seconds']/10,rel_tol=1e-10)
 assert all(x is None for x in w['calls_frame'].values())
snap=[json.loads(l) for l in (O/'snapshots.jsonl').read_text().splitlines()];assert all(x['witness']['status']=='PASS_TYPED_RESTORATION' and x['witness']['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000' for x in snap)
assert snap[1]['host_monotonic']-snap[0]['host_monotonic']>=30
assert json.loads((O/'stop.json').read_text())['verified'];assert (O/'returncode').read_text().strip()=='124'
assert 'Samples lost: 0.' in (O/'perf.stderr').read_text()
tops=json.loads((O/'top20.json').read_text());assert len(tops['main']['top20'])==len(tops['draw-submit']['top20'])==20
assert tops['main']['tid']!=tops['draw-submit']['tid']
report=dict(status='PASS_STATIONARY_CPU_BANK_ONLY',checks=['pinned E2 manifest','30s stabilization','3 windows >=60s','typed Normandy transform at every boundary','CPU units per TID','retired counters unavailable','top20 both TIDs','zero lost samples','SIGINT124 and verified logs'],physical_fps=False)
(O/'test.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
