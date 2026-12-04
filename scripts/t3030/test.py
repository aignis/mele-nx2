"""Directed scale/bracket tests, including wrong advertised scale and modular wrap."""
from analyze import analyze
import json,pathlib

def fixture(bits=64):
 rows=[];t=10**9
 for gap in [100,500]:
  for i in range(9):
   t+=gap*1000000;gpu=int(t/2.5)%(1<<bits)
   rows.append(dict(epoch=len(rows)+1,separation_ms=gap,cpu_before_ns=t-100000,cpu_after_ns=t+100000,gpu_start=gpu,gpu_end=(gpu+100)%(1<<bits),period_ns=2.5/1.627,valid_bits=bits,driver_sha256='a'*64,completed=True))
 return rows
r=analyze(fixture());lo,hi=r['common_interval_ns_per_tick'];assert lo<=2.5<=hi
lo,hi=r['announced_scale_ratio_interval'];assert lo<=1.627<=hi
assert analyze(fixture(29))['common_interval_ns_per_tick']
for mutate in [lambda x:x.pop(),lambda x:x[3].update(completed=False),lambda x:x[4].update(driver_sha256='b'*64),lambda x:x[2].update(gpu_start=x[1]['gpu_start']),lambda x:x[1].update(cpu_after_ns=0)]:
 x=fixture();mutate(x)
 try:analyze(x)
 except ValueError:pass
 else:raise AssertionError('invalid fixture accepted')
x=fixture();x[-1]['gpu_start']+=1000000;assert analyze(x)['common_interval_ns_per_tick'] is None
out=pathlib.Path('V:/masseffect/me1-sw2/out/t3030');out.mkdir(exist_ok=True)
(out/'synthetic-analysis.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS known slope/1.627 ratio/bracket bounds/wrap/5 rejections/inconsistent slope')
