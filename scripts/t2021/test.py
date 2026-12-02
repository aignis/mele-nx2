"""Validate reductions and rejection gates using captured live boundary records."""
from pathlib import Path
import sys,json,copy
from analyze import delta,identities,threads
records=[json.loads(s) for s in (Path(sys.argv[1])/'snapshots.jsonl').read_text().splitlines()];d={x['label']:x for x in records};a=d['window-1-start'];b=d['window-1-end'];r=delta(a,b)
assert abs(sum(r['cpu_ms_frame'].values())-sum(x['cpu_ms_frame'] for x in r['threads'].values()))<1e-8
assert len(identities(a))==len(threads(a['threads']))
for mutate in [lambda x:x['witness'].update(transform_hex='00'*24),lambda x:x['counters'].update(vo_flips=a['counters']['vo_flips']),lambda x:x.update(host_monotonic=a['host_monotonic']+1)]:
 bad=copy.deepcopy(b);mutate(bad)
 try:delta(a,bad)
 except AssertionError:pass
 else:raise AssertionError('invalid window accepted')
aa,bb=copy.deepcopy(a),copy.deepcopy(b);aa['counters']['lift_hle_calls']=2**32-5;bb['counters']['lift_hle_calls']=7
assert abs(delta(aa,bb)['calls_frame']['lift_hle_calls']-12/r['flips'])<1e-12
print('PASS: group totals, TID mapping, transform/frame/duration gates, uint32 wrap')
