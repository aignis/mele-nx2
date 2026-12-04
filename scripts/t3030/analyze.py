"""Estimate ns per raw GPU tick from completion brackets, without fitting away uncertainty."""
import json,statistics,argparse
import math

def analyze(rows,cpu_frequency_hz=None):
 if len(rows)!=18:raise ValueError('require all 18 completed samples')
 if [r['epoch']for r in rows]!=list(range(1,19)):raise ValueError('missing/duplicate/out-of-order epoch')
 identities={(r['driver_sha256'],r['period_ns'],r['valid_bits'])for r in rows}
 if len(identities)!=1:raise ValueError('driver/period/width changed')
 driver,period,bits=next(iter(identities))
 if len(driver)!=64 or not 1<=bits<=64 or not period>0:raise ValueError('invalid identity')
 for r in rows:
  if not r['completed'] or r['cpu_after_ns']<r['cpu_before_ns']:raise ValueError('incomplete or reversed CPU bracket')
 if cpu_frequency_hz is None:
  return dict(status='CONDITIONAL_CPU_FREQUENCY_UNMEASURED',raw_samples=rows,conversion='No ns slope or uncertainty; supply measured CNTFRQ.')
 if not math.isfinite(cpu_frequency_hz) or cpu_frequency_hz<=0:raise ValueError('invalid measured CPU frequency')
 quantum=1e9/cpu_frequency_hz
 rows=[dict(r,cpu_before_ns=r['cpu_before_tick']*quantum,cpu_after_ns=r['cpu_after_tick']*quantum) for r in rows]
 pairs=[];groups={}
 for gap in [100,500]:
  group=[r for r in rows if r['separation_ms']==gap]
  if len(group)!=9:raise ValueError('require nine samples per separation')
  for a,b in zip(group,group[1:]):
   delta=(b['gpu_start']-a['gpu_start'])%(1<<bits)
   if delta<=1 or delta>=(1<<(bits-1)):raise ValueError('zero/ambiguous wrap or reversed GPU clock')
   lo=b['cpu_before_ns']-a['cpu_after_ns']-2*quantum
   hi=b['cpu_after_ns']-a['cpu_before_ns']+2*quantum
   if lo<=0:raise ValueError('overlapping CPU brackets')
   pairs.append(dict(separation_ms=gap,epochs=[a['epoch'],b['epoch']],delta_raw=delta,ns_per_tick_low=lo/(delta+1),ns_per_tick_high=hi/(delta-1),ns_per_tick_mid=(lo+hi)/(2*delta)))
  ps=[p for p in pairs if p['separation_ms']==gap];low=max(p['ns_per_tick_low']for p in ps);high=min(p['ns_per_tick_high']for p in ps)
  groups[gap]=dict(pairs=len(ps),median_ns_per_tick=statistics.median(p['ns_per_tick_mid']for p in ps),interval_ns_per_tick=[low,high]if low<=high else None,compatible_constant_clock=low<=high)
 low=max(p['ns_per_tick_low']for p in pairs);high=min(p['ns_per_tick_high']for p in pairs)
 return dict(cpu_frequency_hz=cpu_frequency_hz,driver_sha256=driver,announced_period_ns=period,valid_bits=bits,groups=groups,pairs=pairs,common_interval_ns_per_tick=[low,high]if low<=high else None,announced_scale_ratio_interval=[low/period,high/period]if low<=high else None,uncertainty='Deterministic completion-bracket bounds including CPU counter and GPU tick quantization; not a statistical confidence interval. Assumes monotonic same-queue clock and less than half-wrap between samples.',limits='No physical GPU accuracy claim without collected console samples. Empty intersection reports incompatible constant slope; no interpolation or outlier removal.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('log');p.add_argument('output');p.add_argument('--cpu-frequency-hz',type=float);a=p.parse_args()
 rows=[json.loads(line.split('SCALE ',1)[1])for line in open(a.log)if line.startswith('SCALE ')]
 result=analyze(rows,a.cpu_frequency_hz);open(a.output,'w').write(json.dumps(result,indent=2)+'\n')
