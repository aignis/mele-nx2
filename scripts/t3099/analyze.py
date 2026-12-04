"""python scripts/t3099/analyze.py SPECS.json RESULT.json
SPECS: {control:{run_dir:...}, f1:{run_dir:...}}. Control needs telemetry only;
f1 additionally needs closed present-waits.jsonl and recorded boundary fields.
"""
import importlib.util,json,sys
from pathlib import Path
p=Path(__file__).parents[1]/'t3088/analyze.py';s=importlib.util.spec_from_file_location('present',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def analyze(specs,out):
 telemetry={}
 for label in ('control','f1'):
  try:telemetry[label]=m.m.windows834.analyze(dict(run_dir=specs[label]['run_dir'],diagnostic='off'))
  except (ValueError,AssertionError,KeyError,OSError,TypeError) as e:telemetry[label]=dict(eligible=False,reasons=[str(e)])
 try:waits=m.recorded(specs['f1'],out.parent,'f1')
 except (ValueError,AssertionError,KeyError,OSError,TypeError) as e:waits=dict(eligible=False,reasons=[str(e)])
 reasons=[]
 for k,v in telemetry.items():
  if not v['eligible']:reasons.append(k+': '+'; '.join(v['reasons']))
 if not waits['eligible']:reasons.append('f1 waits: '+'; '.join(waits['reasons']))
 def geometry(t):
  anchor=t['anchor']['tick_ms']
  return [(w['start_tick']-anchor,w['end_tick']-anchor,[i['seconds'] for i in w['intervals']],[(b['start_tick']-anchor,b['end_tick']-anchor) for b in w['boundary_discarded']]) for w in t['windows']]
 comparison={}
 if all(t['eligible'] for t in telemetry.values()):
  if geometry(telemetry['control'])!=geometry(telemetry['f1']):reasons.append('different window geometry')
  comparison=m.m.windows834.compare(dict(v1=telemetry['control'],t2592=telemetry['f1']))['t2592']
  for t in telemetry.values():
   for w in t['windows']:w['elapsed_ms_frame']=1000*w['seconds']/w['frames']
  comparison['elapsed_ms_frame']=[dict(index=a['index'],control=a['elapsed_ms_frame'],f1=b['elapsed_ms_frame'],f1_minus_control=b['elapsed_ms_frame']-a['elapsed_ms_frame']) for a,b in zip(telemetry['control']['windows'],telemetry['f1']['windows'])]
 return dict(eligible=not reasons,reasons=reasons,telemetry=telemetry,frame_comparison=comparison,f1_waits=waits,control_waits=dict(available=False,reason='F4-V1-T2592 has no present trace producer; no wait subtraction or inferred zero'),limits='Complete #834 intervals, matching geometry and OFF gates; wall frame cadence and main/CP CPU stay separate. Waits only measured in f1; no physical equivalence or causal gain inferred.')
if __name__=='__main__':
 src,out=map(Path,sys.argv[1:]);out.parent.mkdir(parents=True,exist_ok=True);r=analyze(json.loads(src.read_text()),out);out.write_text(json.dumps(r,indent=2)+'\n');sys.exit(0 if r['eligible'] else 2)
