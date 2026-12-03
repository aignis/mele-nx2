import importlib.util,tempfile
from pathlib import Path
spec=importlib.util.spec_from_file_location('extract',Path(__file__).resolve().parents[2]/'scripts/t2677/extract.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def run(ticks,seqs=None):
 with tempfile.TemporaryDirectory() as t:
  p=Path(t);lines=['GFX_DIAG enabled','OVERLAY MARK tramo=1 ts=0']
  for n,tick in enumerate(ticks):
   seq=seqs[n] if seqs else n
   lines.append(f'build=b run=r tick={tick} SAMPLER seq={seq} frames={seq*100} cpu_main_ms=1000 cpu_cp_ms=500 clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200')
  (p/'t8-telemetry.log').write_text('\n'.join(lines));return m.analyze(dict(run_dir=t))
ticks=list(range(0,105001,7000));r=run(ticks);assert r['eligible'],r['reasons'];assert all(w['seconds']>=6 for w in r['windows'])
r=run([t for t in ticks if t!=35000],[i for i,t in enumerate(ticks) if t!=35000]);assert not r['eligible'] and any('sequence gap' in e for e in r['reasons'])
ticks=list(range(0,105001,5000));ticks[7]=38000;r=run(ticks);assert not r['eligible'] and any('cadence>7s' in e for e in r['reasons'])
r=run(list(range(40000,105001,5000)));assert not r['eligible'] and any('bracket' in e for e in r['reasons'])
print('PASS: continuous boundary intervals, real gap, excessive boundary cadence, missing boundary')
