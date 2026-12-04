"""Validate original joint rows before any binary/session identity adapter."""
import hashlib,json
from pathlib import Path

def read(path):
 path=Path(path);rows=[json.loads(l)for l in path.read_text().splitlines()];cuts=[r for r in rows if r.get('kind')=='cut'];ps=[r for r in rows if r.get('kind')=='present'];closed=[r for r in rows if r.get('kind')=='closed'];issues=[]
 ids=[r['cut']for r in cuts]
 if ids!=[0,1,2,3]:issues.append(dict(code='FRAME_ENDPOINTS',expected=[0,1,2,3],observed=ids,missing=[i for i in range(4)if i not in ids]))
 for p in ps:
  for field in ('admitted','waited'):
   duplicates=sorted({t for t in p[field]if p[field].count(t)>1})
   if duplicates:issues.append(dict(code='DUPLICATE_ADMISSIONS' if field=='admitted' else 'DUPLICATE_WAITS',generation=p['generation'],present_id=p['present_id'],tickets=duplicates))
  if p['admitted_overflow'] or p['waited_overflow']:issues.append(dict(code='TICKET_OVERFLOW',present_id=p['present_id']))
 if len({(p['generation'],p['present_id'])for p in ps})!=len(ps):issues.append(dict(code='DUPLICATE_PRESENTATION'))
 if len(closed)!=1 or rows[-1].get('kind')!='closed':issues.append(dict(code='CLOSE_MISSING_OR_DUPLICATED'))
 elif any(closed[0][k]for k in ('loss','pending','unassigned_admissions','unassigned_overflow')):issues.append(dict(code='OPEN_OR_LOST_TAIL'))
 post_done=False
 if len(closed)==1:
  footer=closed[0];count=footer.get('cut_count');done=footer.get('done3_cut_count');post_done=bool(footer.get('required_cuts')==4 and count==len(cuts) and isinstance(done,int) and 0<done<count and footer.get('post_done_cut') is True)
 if not post_done:issues.append(dict(code='POST_THIRD_DONE_CUT_NOT_VERIFIED'))
 intervals=[]
 for a,b in zip(cuts,cuts[1:]):
  valid=bool(a['capture']>0 and a['capture']==b['capture'] and b['cut']==a['cut']+1 and a['rc']==b['rc']==0 and a['handle']>0 and a['handle']==b['handle'] and a['frequency']>0 and a['frequency']==b['frequency'] and b['ticks']>=a['ticks'] and b['wall_ns']>a['wall_ns'])
  intervals.append(dict(begin_cut=a['cut'],end_cut=b['cut'],main_cpu_ticks=b['ticks']-a['ticks'] if valid else None,main_cpu_ns=(b['ticks']-a['ticks'])*1000000000//a['frequency'] if valid else None,wall_ns=b['wall_ns']-a['wall_ns'] if valid else None,valid_endpoints=valid))
 if any(not i['valid_endpoints'] for i in intervals):issues.append(dict(code='INVALID_CPU_ENDPOINTS'))
 return dict(status='REJECTED' if issues else 'LOCAL_FRAME_ROWS_VALID',eligible=not issues,source=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),cut_ids=ids,issues=issues,presentations=ps,intervals=intervals,identity_rows=[r for r in rows if r.get('kind')=='identity'],post_third_done_cut_verified=post_done,done_evidence='original producer footer counters; independent ordered event stream not supplied',physical_or_NRO_verified=False)

