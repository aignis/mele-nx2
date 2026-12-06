"""Read T3694 records embedded in present-trace JSONL, independent of sampler windows.
Wall time before first instrumented dependency bounds runnable opportunity, not CPU
execution or proven useful work. Labels identify slot/value; guest polling outside
lift_videoout_label_pending is unobserved. Reject loss, error and interior truncation.
"""
import argparse,json
from collections import defaultdict
from pathlib import Path

def analyze(path):
 rows=[json.loads(x) for x in Path(path).read_text().splitlines()]
 events=[r for r in rows if r.get('overlap')==1];foot=[r for r in rows if r.get('overlap_closed')==1]
 errors=[];samples=[];tails=[];failed=[];blank=[]
 if len(foot)!=1:return dict(complete=False,errors=['missing/duplicate close'])
 f=foot[0]
 if f.get('writers_at_close') or not f['marked'] or f['reserved']!=f['published'] or f['published']!=len(events) or f['reserved']>f['capacity']:errors.append('unmarked/loss/unpublished/overflow')
 if [e['seq'] for e in events]!=list(range(len(events))):errors.append('event sequence gap')
 groups=defaultdict(list)
 for e in events:
  if e['tid'] in [0,2**64-1]:errors.append('invalid TID')
  groups[e['id']].append(e)
 last_by_tid={}
 for ident,es in groups.items():
  for e in es:
   if e['kind']==1:last_by_tid[e['tid']]=max(ident,last_by_tid.get(e['tid'],0))
 for ident,es in groups.items():
  es=sorted(es,key=lambda e:(e['ns'],e['seq']));ks=defaultdict(list)
  for e in es:ks[e['kind']].append(e)
  if len(ks[1])!=1 or len(ks[2])!=1:errors.append(f'{ident}: admission/return incomplete');continue
  a,b=ks[1][0],ks[2][0]
  if a['tid']!=b['tid'] or a['ns']>b['ns']:errors.append(f'{ident}: principal identity/order')
  if len(ks[3])>1:errors.append(f'{ident}: duplicate handoff')
  waits=[]
  for begin,end in [(5,6),(7,8),(9,10),(11,12),(13,14),(20,21)]:
   stacks=defaultdict(list)
   for e in es:
    if e['kind']==begin:stacks[e['tid']].append(e)
    if e['kind']==end:
     st=stacks[e['tid']]
     if not st:errors.append(f'{ident}: unmatched {end}');continue
     first=st.pop()
     waits.append(dict(kind=begin,tid=e['tid'],begin_ns=first['ns'],end_ns=e['ns'],wall_ns=e['ns']-first['ns'],ticket=first['value'] if begin==5 else None))
     if begin==5 and first['value']!=e['value']:errors.append(f'{ident}: ticket identity')
   if any(stacks.values()):errors.append(f'{ident}: unfinished {begin}')
  if b['value'] or any(e['value'] for k in [4,16] for e in ks[k]):failed.append(ident);continue
  if any(e['value']==2**64-1 for e in ks[19]):blank.append(ident);continue
  if len(ks[4])!=1 or (ks[3] and len(ks[16])!=1):errors.append(f'{ident}: completion missing');continue
  if len(ks[15])!=1:
   if not ks[15] and last_by_tid.get(a['tid'])==ident:tails.append(ident);continue
   errors.append(f'{ident}: first dependency missing/duplicate');continue
  d=ks[15][0]
  if d['tid']!=a['tid'] or d['ns']<b['ns']:errors.append(f'{ident}: dependency identity/order');continue
  tickets=[];starts={}
  for e in es:
   if e['kind']==5:starts[(e['tid'],e['value'])]=e
   if e['kind']==6:
    t=starts.pop((e['tid'],e['value']),None)
    if t:tickets.append((t['ns'],e['ns']))
  intersection=sum(max(0,min(end,d['ns'])-max(start,b['ns'])) for start,end in tickets)
  samples.append(dict(return_ns=b['ns'],first_dependency_ns=d['ns'],present_end_ns=ks[4][0]['ns'],handoff_ns=ks[3][0]['ns'] if ks[3] else None,waits=waits,labels=[dict(ns=e['ns'],tid=e['tid'],slot=e['value']>>32,value=e['value']&0xffffffff) for e in ks[17]],id=ident,principal_tid=a['tid'],ticket_tids=sorted({e['tid'] for e in ks[5]}),admission_ns=b['ns']-a['ns'],opportunity_wall_ns=d['ns']-b['ns'],ticket_overlap_wall_ns=intersection,first_dependency_kind=d['value']))
 return dict(complete=not errors,errors=errors,error_flips=failed,blank_flips=blank,tail_without_next_dependency=tails,events=len(events),cp_wait_main_ns=f.get('cp_wait_main_ns'),samples=samples,limits='Wall opportunity only; no CPU-useful-work claim, no GPU execution timing. Uninstrumented guest polling remains outside coverage.')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('trace',type=Path);p.add_argument('--output',type=Path);a=p.parse_args();r=analyze(a.trace);s=json.dumps(r,indent=2);print(s)
 if a.output:a.output.write_text(s+'\n')
 raise SystemExit(0 if r['complete'] else 1)
