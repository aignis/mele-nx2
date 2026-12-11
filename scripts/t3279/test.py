import json,importlib.util,tempfile
from pathlib import Path
p=Path(__file__).with_name('read.py');s=importlib.util.spec_from_file_location('reader',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def row(**kw):
 d=dict(tick=0,seq=1,generation=1,last_sequence=10,images=6,blanks=3,completed=9,failed=1,host_sequence=6,state=1,valid=1,errno=0,snapshot_busy=0,snapshot_error=0,final=0,clocks=(998,1007,3200),main_ms=200,cp_ms=300);d.update(kw);d.update(available=1,cpu_coherent=1,cpu_generation=d['generation'],cpu_sequence=d['last_sequence'],cpu_after_generation=d['generation'],cpu_after_sequence=d['last_sequence']);return d
a=row();b=row(tick=5000,seq=2,last_sequence=16,images=10,blanks=4,completed=14,failed=2,host_sequence=10,state=2)
r=m.interval(a,b);assert r['eligible'] and r['wall_ms_per_image']==1250 and r['main_ms_per_image']==50 and r['delta']['failed']==1 and r['delta']['blanks']==1
for change in [dict(generation=2),dict(state=8),dict(images=6),dict(completed=15),dict(host_sequence=9),dict(errno=16),dict(seq=3),dict(main_ms=-1),dict(cpu_coherent=0),dict(cpu_after_sequence=99),dict(last_sequence=17),dict(clocks=(1,2,3))]:assert not m.interval(a,{**b,**change})['eligible'],change
with tempfile.TemporaryDirectory() as td:
 p=Path(td);p.joinpath('overlay.log').write_text('OVERLAY MARK tramo=1 ts=0\n');lines=[]
 for i in range(22):
  values=dict(valid=1,generation=1,last_sequence=i*13,completed=i*12,images=i*10,blanks=i*2,failed=i,host_sequence=i*10,state=1)
  values.update(available=1,cpu_coherent=1,cpu_generation=1,cpu_after_generation=1,cpu_sequence=i*13,cpu_after_sequence=i*13)
  fields=' '.join(f'{m.DEFAULT_FIELDS[k]}={v}'for k,v in values.items());lines.append(f'build=b run=r tick={i*5000} SAMPLER seq={i} frames={i*99} cpu_main_ms=1000 cpu_cp_ms=500 clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200 {fields}')
 p.joinpath('t8-telemetry.log').write_text('\n'.join(lines));r=m.analyze(p);assert r['eligible'] and all(w['wall_ms_per_image']==500 and w['observed_blanks']==8 and w['observed_failed']==4 for w in r['windows'])
 p.joinpath('t8-telemetry.log').write_text('\n'.join(l.split(' presentation_valid=')[0] for l in lines));r=m.analyze(p);assert not r['new_metric_available'] and not r['guest_85ms_evaluable']
print('PASS image denominator, blanks/failures, state/generation/identity/clock/CPU gates, three windows and historical fallback')

spec=importlib.util.spec_from_file_location('gate',Path(__file__).with_name('check_composition.py'));gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
try:gate.check(dict(objects=[]),{})
except ValueError:pass
else:raise AssertionError('missing Snapshots rebuilds accepted')
print('PASS composition rejects missing three-consumer rebuild')

