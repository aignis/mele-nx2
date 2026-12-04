"""Lossless native writer join: no interpolation or CPU allocation across cuts."""
import json,hashlib,importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('contract',Path(__file__).parents[1]/'t3310/read.py');contract=importlib.util.module_from_spec(s);s.loader.exec_module(contract)
def load(directory=None,*,joint_trace=None,segments_trace=None):
 d=Path(directory)if directory else None;joint_path=Path(joint_trace)if joint_trace else d/'joint-main.jsonl';segments_path=Path(segments_trace)if segments_trace else next(d.glob('*.segments.json'));rows=[json.loads(l)for l in joint_path.read_text().splitlines()];cuts=[r for r in rows if r['kind']=='common_endpoint'];segments=json.loads(segments_path.read_text());closed=next(r for r in rows if r['kind']=='closed')
 if [c['cut']for c in cuts]!=[0,1,2,3]:raise ValueError('common endpoints require C0...C3')
 legacy=[r for r in rows if r['kind']=='cut']
 if [r['cut']for r in legacy]!=[0,1,2,3]:raise ValueError('native cuts require C0...C3')
 for c,r in zip(cuts,legacy):
  p=c['endpoint']
  if (p['cpu_ticks'],p['cpu_frequency_hz'],p['thread']['handle'],p['cpu_rc'])!=(r['ticks'],r['frequency'],r['handle'],r['rc']):raise ValueError('native/common main endpoints differ')
 a,b=cuts[0]['endpoint'],cuts[-1]['endpoint'];intervals=[]
 for l,r in zip(cuts,cuts[1:]):intervals.append(dict(id='main-'+str(l['cut']),role='main',identity=l['endpoint']['identity'],begin=l['endpoint'],end=r['endpoint'],begin_cut=l['cut'],end_cut=r['cut']))
 for r in segments['segments']:
  # Keep intervals crossing any RV_FRAME cut whole. Open intervals are retained
  # with an absent endpoint and rejected by the contract, never made zero.
  intervals.append(dict(id='cp-'+str(r['sequence']),role='cp',identity=r['begin']['common_endpoint']['identity'],begin=r['begin']['common_endpoint'],**({'end':r['end']['common_endpoint']}if r['closed']and not r['partial']else {})))
 return dict(schema='T3305-system-tick-v1',identity=a['identity'],clock=a['clock'],phase_bounds=[a['before_tick'],b['after_tick']],closed=closed.get('post_done_cut')is True and closed.get('cut_count')==4,loss=int(segments['loss'])+closed['loss'],intervals=intervals)

def read(joint_trace,segments_trace,expected=None):
 data=load(joint_trace=joint_trace,segments_trace=segments_trace);r=contract.analyze(data,expected)
 r['sources']={name:dict(path=str(Path(p).resolve()),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())for name,p in [('joint_trace',joint_trace),('segments_trace',segments_trace)]}
 return r
