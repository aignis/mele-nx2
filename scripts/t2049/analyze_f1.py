"""Reduce THOR-2 raw snapshots without assigning blocked time from sampled PCs."""
from pathlib import Path
import json,re,struct,statistics,sys

def threads(s):
 out={}
 for part in s.split('TID ')[1:]:
  lines=part.splitlines();tid=int(lines[0]);stat=lines[1];fields=stat.rsplit(')',1)[1].split();runtime,runqueue,slices=map(int,lines[2].split())
  out[tid]=dict(runtime_ns=runtime,runqueue_ns=runqueue,slices=slices,state=fields[0],wchan=lines[3])
 return out

def identities(rec):
 ts=threads(rec['threads']);out={rec['witness']['pid']:dict(role='main',guest_fn='0x80',slot=-1)}
 for slot in rec['slots']:
  b=bytes.fromhex(rec['descriptors'][slot['pthread']]);tid=struct.unpack_from('<I',b,208)[0]
  assert tid in ts,(slot,tid)
  assert tid not in out
  out[tid]=dict(role='draw-submit' if slot['slot']==15 else 'other',guest_fn=slot['fn'],slot=slot['slot'])
 return out

def delta(a,b):
 assert a['witness']['status']==b['witness']['status']=='PASS_TYPED_RESTORATION'
 assert a['witness']['transform_hex']==b['witness']['transform_hex']
 elapsed=b['host_monotonic']-a['host_monotonic'];assert elapsed>=59.9
 frames=b['counters']['vo_flips']-a['counters']['vo_flips'];assert frames>0
 aa,bb=threads(a['threads']),threads(b['threads']);ids=identities(a);assert identities(b)==ids
 assert aa.keys()==bb.keys(),'thread lifecycle changed inside window'
 cpu={}
 for tid in aa:
  ns=bb[tid]['runtime_ns']-aa[tid]['runtime_ns'];assert ns>=0
  cpu[tid]=dict(**ids.get(tid,dict(role='unmapped',guest_fn=None,slot=None)),cpu_ms_frame=ns/1e6/frames,cpu_percent=ns/elapsed/1e7,runqueue_ms_frame=(bb[tid]['runqueue_ns']-aa[tid]['runqueue_ns'])/1e6/frames,start_state=aa[tid]['state'],end_state=bb[tid]['state'],start_wchan=aa[tid]['wchan'],end_wchan=bb[tid]['wchan'])
 groups={g:sum(x['cpu_ms_frame'] for x in cpu.values() if (x['role'] if x['role'] in ['main','draw-submit'] else 'other')==g) for g in ['main','draw-submit','other']}
 calls={n:None for n in ['lift_hle_calls','lift_fast_hle_calls','recomp_lookup_calls']}
 return dict(seconds=elapsed,flips=frames,submitflip_s=frames/elapsed,cpu_ms_frame=groups,calls_frame=calls,threads=cpu,boundary_observer_seconds=[a['elapsed_observer'],b['elapsed_observer']])

def spread(v):
 
 if all(x is None for x in v):return dict(n=len(v),mean=None,sd=None,min=None,max=None,cv_percent=None)
 mean=statistics.mean(v);sd=statistics.stdev(v) if len(v)>1 else None
 return dict(n=len(v),mean=mean,sd=sd,min=min(v),max=max(v),cv_percent=100*sd/mean if mean and sd is not None else None)

def analyze(o):
 records=[json.loads(l) for l in (o/'snapshots.jsonl').read_text().splitlines()];d={r['label']:r for r in records}
 assert d['stabilization-end']['host_monotonic']-d['stabilization-start']['host_monotonic']>=30
 windows=[delta(d[f'window-{i}-start'],d[f'window-{i}-end']) for i in [1,2,3]]
 assert len({r['witness']['transform_hex'] for r in records})==1
 summary=dict(submitflip_s=spread([w['submitflip_s'] for w in windows]),cpu_ms_frame={g:spread([w['cpu_ms_frame'][g] for w in windows]) for g in windows[0]['cpu_ms_frame']},calls_frame={g:spread([w['calls_frame'][g] for w in windows]) for g in windows[0]['calls_frame']})
 result=dict(status='MEASURED_CPU_BANK_ONLY',windows=windows,summary=summary,identity=identities(records[0]),limits=['Retired1.4 counters are TLS/unavailable to this external reader; null is not zero calls.','SubmitFlip requests are not rendered FPS.','Boundary reads are sequential, not an atomic process snapshot.','pthread+208 verified against live TIDs; mapping must be revalidated for a new libc.','Drawing identity is slot15, dynamically corroborated by me1_gnm_dispatch samples; not inferred from guest entry alone.'])
 (o/'results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':analyze(Path(sys.argv[1]))
