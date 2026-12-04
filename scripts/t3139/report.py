"""python scripts/t3139/report.py VERIFIED_RUN OUT_DIRECTORY"""
from pathlib import Path
import sys,subprocess,json,importlib.util,hashlib
W=Path(__file__).resolve().parents[2];run=Path(sys.argv[1]);O=Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
p=subprocess.run([sys.executable,str(W/'scripts/t3136/compare.py'),str(run),str(O/'comparison.json')]);assert p.returncode in (0,2)
r=json.loads((O/'comparison.json').read_text());s=importlib.util.spec_from_file_location('reader',W/'scripts/t3088/analyze.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
try:trace=m.invocation(run/'present-waits.jsonl')
except (AssertionError,ValueError,KeyError,OSError) as e:trace=dict(eligible=False,reasons=[str(e)])
(O/'invocations.json').write_text(json.dumps(trace,indent=2))
rows=[]
for label,t in r['telemetry'].items():
 for w in t.get('windows',[]):
  row=dict(label=label,index=w['index'],frames=w['frames'],coverage_s=w['seconds'],main_ms_frame=w['main_ms_frame'],cp_ms_frame=w['cp_ms_frame'],elapsed_ms_frame=1000*w['seconds']/w['frames'] if w['frames'] else None,telemetry_eligible=t['eligible'],reasons=t['reasons'])
  if label=='f1' and r['f1_waits'].get('eligible'):
   wait=next(x for x in r['f1_waits']['windows'] if x['index']==w['index']);row['wait_ms_frame']=wait['ms_frame']
  rows.append(row)
summary=dict(task='T3139',comparison_eligible=r['eligible'],comparison_reasons=r['reasons'],windows=rows,trace_eligible=trace['eligible'],trace_reasons=trace.get('reasons',[]),wait_windows_eligible=r['f1_waits']['eligible'],wait_reasons=r['f1_waits'].get('reasons',[]),run=str(run),hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in run.iterdir() if p.name in ['present-waits.jsonl','t8-telemetry.log','overlay.log']},limits='Standalone valid measurements do not waive matching geometry/comparison gates. Present and waits are host wall time, not GPU execution. Control has no present trace producer.')
(O/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
