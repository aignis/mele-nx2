"""Audit preserved 16 legs and export pair times without contacting Thor."""
from pathlib import Path
import argparse,json,csv,math,statistics
from pairs import gate,sha,evaluate
p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);a=p.parse_args();m=json.loads(a.manifest.read_text());gate(m);out=Path(m['output']);rows=json.loads((out/'windows.json').read_text());assert len(rows)==16
hashes={};cadence=[]
for i,r in enumerate(rows):
 mode='instruction' if i%2==0 else 'block';assert r['leg']==i and r['mode']==mode and r['binary_sha256']==m[mode]['binary_sha256'];d=out/f'{i:02d}-{mode}';text=(d/'stdout').read_text();timings=[json.loads(l)for l in text.splitlines()if l.startswith('{')];assert timings==[r['timing']];t=r['timing'];assert t['traversals']==1152*m['repetitions'] and t['diagnostics'] is False;assert abs(t['ns']-t['ns_per_traversal']*t['traversals'])<1
 assert 'PASS cases=1152 callbacks=576 diagnostics=OFF' in text
 obs=[json.loads(l)for l in (d/'clocks.jsonl').read_text().splitlines()];assert len(obs)>=2 and sha(d/'clocks.jsonl')==r['clocks_sha256'];gaps=[b['monotonic']-a['monotonic'] for a,b in zip(obs,obs[1:])];assert min(gaps)>0;cadence.append(dict(leg=i,samples=len(obs),span_seconds=obs[-1]['monotonic']-obs[0]['monotonic'],max_gap_seconds=max(gaps)))
 for name in ['stdout','clocks.jsonl']:hashes[str((d/name).relative_to(out))]=sha(d/name)
assert len({r['timing']['checksum']for r in rows})==1
existing=json.loads((out/'evaluation.json').read_text());recomputed=evaluate(rows);assert existing==recomputed
pair_rows=[]
for i in range(8):
 a_,b_=rows[2*i:2*i+2];x,y=a_['timing']['ns_per_traversal'],b_['timing']['ns_per_traversal'];pair_rows.append(dict(pair=i+1,t2903_ns=x,t2915_ns=y,delta_percent=100*(y/x-1)))
with (out/'pairs.csv').open('w',newline='')as f:
 w=csv.DictWriter(f,fieldnames=list(pair_rows[0]));w.writeheader();w.writerows(pair_rows)
frequencies={}
for r in rows:
 for path,v in r['frequency_khz'].items():
  x=frequencies.setdefault(path,dict(minimum=v['minimum'],maximum=v['maximum'],samples=0));x['minimum']=min(x['minimum'],v['minimum']);x['maximum']=max(x['maximum'],v['maximum']);x['samples']+=v['samples']
for name in ['windows.json','evaluation.json','adb.jsonl','pairs.csv']:hashes[name]=sha(out/name)
result=dict(task='T2931',status='PASS_8_ALTERNATING_THOR_PAIRS',pairs=pair_rows,summary=recomputed,clock_cadence=cadence,frequencies_khz=frequencies,evidence_sha256=hashes,manifest_sha256=sha(a.manifest),total_timed_traversals=sum(r['timing']['traversals']for r in rows),limits=['DVFS observed, no fixed frequency or CPU affinity. CI is descriptive, not control of frequency/temperature.','Time includes two clock reads; setup, warmup, reference state/memory equivalence and validation excluded.','Ordered writes and interior quotas/callback equivalence anchored to T2903 and T2915 native+ARM64 receipts with exact candidate source/helpers; actual OFF binaries check full final state/memory against instruction reference on Thor.','Only the same synthetic parent/child fixtures; no corpus-wide, whole-game, CP/GPU or physical Switch claim.'])
(out/'verified-evaluation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],summary=recomputed,frequencies_khz=frequencies),indent=2))
