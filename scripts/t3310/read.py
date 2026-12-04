"""T3305 shared system-tick interval concurrency; never scheduler simultaneity.
Original JSON schema is exported in contract.json. No runtime producers edited.
"""
import json,sys,hashlib
from pathlib import Path

def require(ok,message):
 if not ok:raise ValueError(message)
def integer(x):return type(x)is int

def analyze(data,expected=None):
 out=dict(schema='T3310-v1',eligible=False,issues=[],intervals=[],pairs=[],concurrency=None,exact_simultaneous_execution_ns=None,cpu_prorated=False)
 try:
  require(data['schema']=='T3305-system-tick-v1','unknown clock contract');identity=data['identity'];out['identity']=identity
  require(set(identity)=={'build','run','marker','phase','epoch','generation'},'incomplete phase identity')
  require(identity['phase'] in ('OFF','joint') and identity['epoch']>0 and identity['generation']>0,'invalid phase/epoch/generation')
  if expected is not None:require(all(identity[k]==v for k,v in expected.items()),'clock trace identity mismatch')
  clock=data['clock'];require(clock['source']=='system_tick' and integer(clock['frequency_hz']) and clock['frequency_hz']>0,'missing system tick frequency')
  require(clock['origin'] and clock['origin_verified']is True and clock['origin_evidence'],'system tick origin not accredited')
  require(clock['offset_ticks']==0,'clock offset: no implicit normalization');frequency=clock['frequency_hz'];out['clock']=clock
  a,b=data['phase_bounds'];require(integer(a)and integer(b)and a<b,'invalid phase bounds')
  require(data['closed']is True and data['loss']==0,'trace not closed/lost')
  seen=set();valid=[]
  for raw in data['intervals']:
   q=dict(id=raw.get('id'),valid=False,cpu_ns=None,cpu_ticks=None,issues=[])
   try:
    require(raw['id']not in seen,'duplicate interval ID');seen.add(raw['id'])
    require(raw['identity']==identity,'segment crosses phase identity');require(raw['role']in ('main','cp'),'unknown role');q['role']=raw['role']
    left,right=raw['begin'],raw['end']
    for p in (left,right):
     require(p['clock']==clock,'clock origin/frequency/offset mismatch');require(p['identity']==identity,'endpoint phase mismatch')
     require(p['cpu_rc']==0 and p['cpu_frequency_hz']==frequency,'CPU query/frequency failure')
     require(integer(p['before_tick'])and integer(p['after_tick'])and p['before_tick']<=p['after_tick'],'invalid CPU query bounds')
     require(integer(p['cpu_ticks'])and p['cpu_ticks']>=0,'missing/invalid CPU endpoint')
     require(p['thread']['handle']>0 and p['thread']['tid']>0 and p['thread']['generation']>0,'invalid thread identity')
    require(left['thread']==right['thread'],'thread endpoint identity changed')
    require(a<=left['before_tick']<=left['after_tick']<=right['before_tick']<=right['after_tick']<=b,'crossed segment or unordered/outside phase endpoints')
    dt=right['cpu_ticks']-left['cpu_ticks'];require(dt>=0 and dt<=right['after_tick']-left['before_tick'],'CPU regression or exceeds possible wall')
    q.update(valid=True,thread=left['thread'],cpu_ticks=dt,cpu_ns=dt*1000000000//frequency,begin_bounds=[left['before_tick'],left['after_tick']],end_bounds=[right['before_tick'],right['after_tick']],query_uncertainty_ticks=(left['after_tick']-left['before_tick'])+(right['after_tick']-right['before_tick']),cpu_scope='whole original interval; never clipped to concurrency')
    q['begin_cut']=raw.get('begin_cut');q['end_cut']=raw.get('end_cut')
    valid.append(q)
   except (ValueError,KeyError,TypeError)as e:q['issues'].append(str(e));out['issues'].append(str(raw.get('id'))+': '+str(e))
   out['intervals'].append(q)
  main=[q for q in valid if q['role']=='main'];cp=[q for q in valid if q['role']=='cp'];require(main and cp,'missing complete main/CP intervals')
  # Same role/thread intervals may not double-count the same consumption.
  for i,q in enumerate(valid):
   for r in valid[i+1:]:
    require(not(q['role']!=r['role'] and q['thread']==r['thread']),'main/CP alias is same thread')
    if q['thread']==r['thread']:
     require(q['end_bounds'][0]<=r['begin_bounds'][1]or r['end_bounds'][0]<=q['begin_bounds'][1],'overlapping whole CPU intervals for same thread')
  lower=[];upper=[]
  for m in main:
   for c in cp:
    lo=(max(m['begin_bounds'][1],c['begin_bounds'][1]),min(m['end_bounds'][0],c['end_bounds'][0]));hi=(max(m['begin_bounds'][0],c['begin_bounds'][0]),min(m['end_bounds'][1],c['end_bounds'][1]));l=max(0,lo[1]-lo[0]);h=max(0,hi[1]-hi[0]);lower.append(lo);upper.append(hi)
    out['pairs'].append(dict(main=m['id'],cp=c['id'],concurrency_ticks_bounds=[l,h],uncertainty_ticks=h-l,cpu_attributed_to_intersection=None))
  def union_length(spans):
   total=0;end=None
   for l,h in sorted((l,h)for l,h in spans if h>l):
    total+=max(0,h-max(l,end if end is not None else l));end=max(h,end if end is not None else h)
   return total
  lo,hi=union_length(lower),union_length(upper)
  out['concurrency']=dict(ticks_bounds=[lo,hi],ns_bounds=[lo*1000000000//frequency,(hi*1000000000+frequency-1)//frequency],definition='Union of complete main/CP scope intersections, bounded by CPU query timestamps; concurrent scopes may contain sleeping threads.')
  out['eligible']=not out['issues']
 except (ValueError,KeyError,TypeError)as e:out['issues'].append(str(e))
 out['limits']=['Outstanding tickets describe pending work, not CPU execution.','Concurrency of scope intervals is not duration of simultaneous execution.','Whole-interval CPU retained once; no proportional CPU allocation when scopes intersect.','Crossed/lost segments excluded as incomplete; never clipped, interpolated or replaced with zero.','Origin accreditation is an explicit producer evidence requirement; matching numeric ticks alone does not establish a shared clock.']
 return out

def read(path,expected=None):
 p=Path(path);r=analyze(json.loads(p.read_text()),expected);r['source']=dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest());return r
if __name__=='__main__':
 r=read(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+'\n');print('eligible',r['eligible'])

