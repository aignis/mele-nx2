"""python scripts/t3129/analyze.py RUN_DIRECTORY OUTPUT.json
Read T3116/T3125 segments; reuse T3116 test.py reconciliation rules.
Frame numbers are capture-local, starting at zero. Never interpolate cross-frame CPU.
"""
from pathlib import Path
import hashlib,json,sys

def analyze(data):
 if data['schema']!=1:raise ValueError('unsupported segments schema')
 rs=data['segments'];loss=bool(data['loss']);generation=data['generation']
 if len({r['sequence'] for r in rs})!=len(rs):raise ValueError('duplicate interval sequence')
 if any(r['generation']!=generation for r in rs):raise ValueError('mixed generations')
 closed=[r for r in rs if r['closed']]
 if any(a['end']['wall_ns']>b['begin']['wall_ns'] for a,b in zip(closed,closed[1:])):raise ValueError('overlapping intervals')
 tickets=[];frames={};cross=[];issues=[]
 for r in rs:
  if r['first_frame']>r['last_frame']:raise ValueError('reversed frame interval')
  if not r['closed'] or r['partial'] or not r['cpu_valid']:issues.append(dict(sequence=r['sequence'],ticket=r['ticket'],open=not r['closed'],partial=r['partial'],invalid_cpu=not r['cpu_valid']))
 for t in data['tickets']:
  rr=[r for r in rs if r['kind']==0 and r['ticket']==t['ticket']]
  # Same reconciliation as T3116/test.py; one segment contributes once, irrespective of frame span.
  cpu=sum(r['cpu_ns'] or 0 for r in rr);wall=sum(r['wall_ns'] for r in rr)
  if (t['known_cpu_ns'],t['resumed_wall_ns'],t['segments'])!=(cpu,wall,len(rr)):raise ValueError('ticket reconciliation failed')
  complete=bool(t['complete'] and not loss and t['ticket'] and all(r['closed'] and r['cpu_valid'] and not r['partial'] for r in rr))
  tickets.append(dict(t,complete=complete,cpu_ns=cpu if complete else None,wall_ns=wall if complete else None,first_frame=min(r['first_frame'] for r in rr),last_frame=max(r['last_frame'] for r in rr)))
 if len({t['ticket'] for t in tickets})!=len(tickets):raise ValueError('duplicate ticket total')
 if {r['ticket'] for r in rs if r['kind']==0}!={t['ticket'] for t in tickets}:raise ValueError('ticket coverage mismatch')
 for r in rs:
  if r['first_frame']!=r['last_frame']:
   cross.append(dict(sequence=r['sequence'],ticket=r['ticket'],kind=r['kind'],first_frame=r['first_frame'],last_frame=r['last_frame'],known_cpu_ns=r['cpu_ns'],known_wall_ns=r['wall_ns'],closed=r['closed'],partial=r['partial']))
   continue
  f=frames.setdefault(r['first_frame'],dict(frame=r['first_frame'],known_cpu_ns=0,known_wall_ns=0,resumed_cpu_ns=0,resumed_wall_ns=0,gap_cpu_ns=0,instrumentation_cpu_ns=0,complete=not loss,sequences=[],tickets=set()))
  f['known_cpu_ns']+=r['cpu_ns'] or 0;f['known_wall_ns']+=r['wall_ns'];f['sequences'].append(r['sequence']);f['complete']&=r['closed'] and not r['partial'] and r['cpu_valid']
  f[{0:'resumed_cpu_ns',1:'gap_cpu_ns',2:'instrumentation_cpu_ns'}[r['kind']]]+=r['cpu_ns'] or 0
  if r['kind']==0:f['resumed_wall_ns']+=r['wall_ns'];f['tickets'].add(r['ticket'])
 for f in frames.values():
  f['tickets']=sorted(f['tickets']);f['cross_frame_sequences']=[r['sequence'] for r in cross if r['first_frame']<=f['frame']<=r['last_frame']]
  if f['cross_frame_sequences']:f['complete']=False
  f['by_ticket']=[dict(ticket=ticket,known_cpu_ns=sum(r['cpu_ns'] or 0 for r in rs if r['kind']==0 and r['ticket']==ticket and r['first_frame']==r['last_frame']==f['frame']),known_wall_ns=sum(r['wall_ns'] for r in rs if r['kind']==0 and r['ticket']==ticket and r['first_frame']==r['last_frame']==f['frame'])) for ticket in f['tickets']]
  f['cpu_ns']=f['known_cpu_ns'] if f['complete'] else None;f['wall_ns']=f['known_wall_ns'] if f['complete'] else None
 g=data['global'];complete=bool(g['complete'] and not loss and not issues and all(t['complete'] for t in tickets))
 if g['complete']:
  if abs(g['delta_cpu_ns']-sum(g[k] for k in ['resumed_cpu_ns','gap_cpu_ns','instrumentation_cpu_ns']))>=max(1,len(rs)):raise ValueError('global CPU reconciliation failed')
  if g['wall_ns']!=g['interval_wall_ns']:raise ValueError('global wall reconciliation failed')
 return dict(generation=generation,loss=loss,complete=complete,tickets=tickets,frames=sorted(frames.values(),key=lambda f:f['frame']),cross_frame_intervals=cross,issues=issues,total=dict(unique_tickets=len(tickets),known_ticket_cpu_ns=sum(t['known_cpu_ns'] for t in tickets),known_ticket_wall_ns=sum(t['resumed_wall_ns'] for t in tickets),cpu_ns=sum(t['known_cpu_ns'] for t in tickets) if complete else None,wall_ns=sum(t['resumed_wall_ns'] for t in tickets) if complete else None),global_observed=g,limits=data['limits']+['Frame buckets exclude cross-frame intervals; those appear once separately, without interpolation.','Known sums on incomplete captures are observations, not complete totals. Ticket wall sums resumed work; latency includes gaps. Frame IDs and ticket IDs are scoped to this file/generation.'])

def run(directory):
 files=sorted(Path(directory).rglob('*.segments.json'))
 if not files:raise ValueError('no *.segments.json in run directory; capture absent/OFF is not zero CPU')
 captures=[]
 for p in files:
  try:d=analyze(json.loads(p.read_text(encoding='utf-8-sig')))
  except (ValueError,KeyError,TypeError) as e:raise ValueError(str(p)+': '+str(e)) from e
  captures.append(dict(file=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),**d))
 return dict(status='COMPLETE' if all(c['complete'] for c in captures) else 'INCOMPLETE',captures=captures)
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit(__doc__)
 result=run(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(result['captures']),'captures')

