"""Verify all 78 retained runs and pinned combinations without rerunning Thor."""
from pathlib import Path
import json,hashlib,re,math,statistics,argparse
p=argparse.ArgumentParser();p.add_argument('root',type=Path);a=p.parse_args();W=a.root
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();results=[]
for label in ['off','core','prefix']:
 d=W/label;pr=json.loads((d/'preregistration.json').read_text())
 for name,h in pr['pins'].items():assert sha(name)==h,name
 rows=[json.loads(p.read_text()) for p in d.glob('*-analysis.json')];assert len(rows)==26
 for r in rows:
  assert r['functional'],r['run'];base=d/r['run'];ex=json.loads((base/'execution.json').read_text());v=pr['variants'][r['variant']]
  assert ex['environment']==pr['environment'];assert ex['binary_sha256']==v['sha256']==sha(v['binary'])
  assert ex['environment']['ME1_FAST_HLE']=='1' and ex['environment']['T84_MODE']=='passive'
  lines=(base/'device/startup.log').read_text().splitlines();sel=[l for l in lines if l.startswith('CPU_REGIONS ')];access=[l for l in lines if l.startswith('CPU_ACCESS ')]
  if label=='off' and r['variant']=='control':assert not sel and not access
  else:
   mask={'arm64':0,'cpp':1,'prefix':2}[v['selection']];assert len(sel)==len(access)==1
   assert f'mask={mask} core={mask&1} prefix={mask>>1} frozen=1' in sel[0]
   assert 'requested=0 applied=0' in access[0] and 'errno=0' in access[0]
  assert (base/'device/capture.json').exists()
 aa=json.loads((d/'aa.json').read_text());assert all(x['stable'] for x in aa.values())
 pairs=json.loads((d/'pairs.json').read_text());assert len(pairs)==8
 comp=json.loads((d/'comparison.json').read_text());assert not any(x['numerical_threshold_met'] for x in comp['comparison'].values())
 results.append(dict(comparison=label,functional_runs=len(rows),metrics=comp['comparison'],noise={k:v['noise'] for k,v in aa.items()},signatures={k:sum(p['signature']['status']==k for p in pairs) for k in ['MISMATCH','MATCHED_OBSERVED_SCOPE']},work_ranges={k:[min(p['work_ratios'][k] for p in pairs),max(p['work_ratios'][k] for p in pairs)] for k in ['blocks_delta','pm4_bytes','pm4_buffers']},snapshot_limit_violations=sum(not r['snapshot_within_limits'] for r in rows)))
local=[dict(re.findall(r'(\w+)=([^\s]+)',l)) for l in (W/'core.log').read_text().splitlines() if l.startswith('TIMING ')]
ratio=math.exp(statistics.mean(math.log(int(r['cpp_ns'])/int(r['arm_ns'])) for r in local));assert len(local)==8
out=dict(status='PASS',functional_runs=78,comparisons=results,local_core_ratio=ratio,local_scope='Eight short rounds, not calibrated game timing; exact payload native equivalence is certified separately.',selection=False)
(W/'review.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
