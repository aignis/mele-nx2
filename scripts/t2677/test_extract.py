import importlib.util,tempfile
from pathlib import Path
p=Path(__file__).with_name('extract.py');spec=importlib.util.spec_from_file_location('extract',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as t:
 d=Path(t);lines=['GFX_DIAG enabled','OVERLAY MARK tramo=1 ts=0']
 for seq in range(22):
  lines.append(f'build=b run=r tick={seq*5000} SAMPLER seq={seq} frames={seq*100} cpu_main_ms=1000 cpu_cp_ms=500 clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200')
 (d/'t8-telemetry.log').write_text('\n'.join(lines));s=m.analyze(dict(run_dir=t));assert s['eligible'];assert s['metrics']['main']['weighted_ms_frame']==10;assert s['metrics']['cp']['weighted_ms_frame']==5
 result=m.compare(dict(v1=s,t2592=s,r3=s));assert not result['r3']['cp']['above_internal_variation']
 assert not m.analyze(dict(run_dir=t,diagnostic='off'))['eligible']
 (d/'t8-telemetry.log').write_text('\n'.join(lines).replace('GFX_DIAG enabled',''))
 assert m.analyze(dict(run_dir=t,diagnostic='off'))['eligible']
 (d/'t8-telemetry.log').write_text('\n'.join(lines).replace('clk_gpu_mhz=1007','clk_gpu_mhz=999'));assert not m.analyze(dict(run_dir=t))['eligible']
print('PASS: fixed windows, interval CPU weighting, null comparison, clock exclusion')

with tempfile.TemporaryDirectory() as t:
 p=Path(t);p.joinpath('overlay.log').write_text('OVERLAY MARK tramo=1 ts=1358595158816\n')
 assert m.marker_anchor(p)['tick_ms']==1358595
 p.joinpath('overlay.log').write_text('')
 try:m.marker_anchor(p)
 except AssertionError:pass
 else:raise AssertionError('missing marker accepted')
print('PASS: persisted real marker conversion, missing marker rejection')
