"""Lossless native writer join: no interpolation or CPU allocation across cuts."""
import json,importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('contract',Path(__file__).parents[1]/'t3310/read.py');contract=importlib.util.module_from_spec(s);s.loader.exec_module(contract)
def load(directory):
 d=Path(directory);rows=[json.loads(l)for l in (d/'joint-main.jsonl').read_text().splitlines()];cuts=[r for r in rows if r['kind']=='common_endpoint'];segments=json.loads(next(d.glob('*.segments.json')).read_text());closed=next(r for r in rows if r['kind']=='closed')
 a,b=cuts[0]['endpoint'],cuts[-1]['endpoint'];intervals=[]
 for l,r in zip(cuts,cuts[1:]):intervals.append(dict(id='main-'+str(l['cut']),role='main',identity=l['endpoint']['identity'],begin=l['endpoint'],end=r['endpoint'],begin_cut=l['cut'],end_cut=r['cut']))
 for r in segments['segments']:
  # Keep intervals crossing any RV_FRAME cut whole. Open intervals are retained
  # with an absent endpoint and rejected by the contract, never made zero.
  intervals.append(dict(id='cp-'+str(r['sequence']),role='cp',identity=r['begin']['common_endpoint']['identity'],begin=r['begin']['common_endpoint'],**({'end':r['end']['common_endpoint']}if r['closed']else {})))
 return dict(schema='T3305-system-tick-v1',identity=a['identity'],clock=a['clock'],phase_bounds=[min([a['before_tick']]+[r['begin']['before_tick']for r in intervals]),max([b['after_tick']]+[r.get('end',r['begin'])['after_tick']for r in intervals])],closed=True,loss=int(segments['loss'])+closed['loss'],intervals=intervals)
