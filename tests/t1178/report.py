"""Offline audit of all retained functional, noise, work and strict signatures."""
from pathlib import Path
import argparse,hashlib,json,shutil,statistics
import analyze,finalize,equivalence
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out.resolve();pr=json.loads((w/'preregistration.json').read_text());rows=json.loads((w/'runs.json').read_text())
for f,h in pr['pins'].items():assert analyze.sha(f)==h,f
assert len(rows)==24 and all(r['functional'] for r in rows)
for row in rows:
 fresh=analyze.analyze_run(w/row['run']);assert all(fresh[k]==row[k] for k in fresh)
 ex=json.loads((w/row['run']/'execution.json').read_text());assert ex['binary_sha256']==pr['variants'][row['variant']]['sha256'];assert ex['environment']==pr['environment']
 d=w/row['run']/'device';assert not (d/'qemu.log').exists() or analyze.sha(d/'qemu.log')==analyze.sha(d/'startup.log')
 if not (d/'qemu.log').exists():shutil.copyfile(d/'startup.log',d/'qemu.log')
 if not (d/'capture.json').exists():finalize.finalize(d)
pairs=[]
for phase,n,offset in [('AA',4,0),('AB',8,8)]:
 for i in range(n):
  x,y=rows[offset+2*i:offset+2*i+2]
  if phase=='AB':x,y=(next(r for r in [x,y] if r['variant']=='control'),next(r for r in [x,y] if r['variant']=='candidate'))
  elif i%2:x,y=y,x
  strict=equivalence.compare(w/x['run']/'device',w/y['run']/'device');(w/('%s-strict-%02d.json'%(phase,i+1))).write_text(json.dumps(strict,indent=2)+'\n')
  ratios={k:y['work'][k]/x['work'][k] for k in ['blocks_delta','pm4_bytes','pm4_buffers']};events_equal=x['work']['event_counts']==y['work']['event_counts']
  pairs.append(dict(phase=phase,pair=i+1,left=x['run'],right=y['run'],work_ratios=ratios,events_equal=events_equal,coarse_within_limits=events_equal and all(.9<=v<=1.1 for v in ratios.values()),checkpoints_equal=x['work']['checkpoints']==y['work']['checkpoints'],strict_status=strict['status']))
result=dict(functional_passes=len(rows),AA=json.loads((w/'aa.json').read_text()),comparison=json.loads((w/'comparison.json').read_text())['comparison'],work_pairs=pairs,snapshot_late_runs=[r['run'] for r in rows if not r['snapshot_within_limits']],medians_ms_per_flip={v:{k:statistics.median(r[k] for r in rows[8:] if r['variant']==v) for k in ['main_cpu_ms_per_flip','process_cpu_ms_per_flip']} for v in ['control','candidate']},work_equivalence_certified=False,selection=False,reason='Performance thresholds not met; work differences, strict signatures and late role observations retained. No normalization by variable polling.',limits=pr['limits'])
(w/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ['limits','work_pairs']},indent=2))
