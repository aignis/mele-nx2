"""Per-cut CPU/lifecycle deltas and exclusive main wait ledger; never fill missing threads with zero."""
import json,sys,re
from pathlib import Path
KINDS=['unattributed','ticket','gpu','lock','condition','semaphore','timer','spin','event','flip','join','io']
def key(p):return (p['tid'],p['generation'],p['slot'],p['role'])
def delta(a,b):
 why=[]
 if a['rc']or b['rc']:why.append('kernel_read_error')
 if not a['tid']or key(a)!=key(b)or not a['handle']or a['handle']!=b['handle']:why.append('identity_changed_or_missing')
 if not a['frequency']or a['frequency']!=b['frequency']:why.append('frequency_changed_or_missing')
 if b['ticks']<a['ticks']or b['wall_end']<a['wall_end']:why.append('counter_backwards')
 return dict(valid=not why,reasons=why,cpu_ticks=None if why else b['ticks']-a['ticks'],cpu_ns=None if why else (b['ticks']-a['ticks'])*1000000000//a['frequency'],wall_ns=None if why else b['wall_end']-a['wall_end'],query_uncertainty_ns=(a['wall_end']-a['wall_begin'])+(b['wall_end']-b['wall_begin']))
def read(path):
 rows=[json.loads(l)for l in Path(path).read_text().splitlines()];cuts=[r for r in rows if r['kind']=='cut'];life=[r for r in rows if r['kind']=='lifetime'];closed=[r for r in rows if r['kind']=='closed'];result=[];sessions=[r for r in rows if r['kind']=='session'];session_errors=[]
 if len(sessions)!=1:session_errors.append('missing_or_duplicate_session')
 elif any(re.fullmatch('[0-9a-f]{32}',sessions[0].get(k,''))is None for k in ['build','run']):session_errors.append('invalid_build_run')
 elif not sessions[0]['capture']or any(c['capture']!=sessions[0]['capture']for c in cuts):session_errors.append('foreign_capture')
 for a,b in zip(cuts,cuts[1:]):
  why=list(session_errors)
  if len(closed)!=1 or closed[0]['loss']:why.append('capture_record_loss_or_missing_close')
  if a['capture']!=b['capture']or b['cut']!=a['cut']+1:why.append('cut_discontinuity')
  if a['registry_result']<1 or b['registry_result']<1:why.append('registry_unavailable')
  left={key(p):p for p in a['threads']};right={key(p):p for p in b['threads']};threads=[]
  relevant=[p for p in life if a['threads']and b['threads']and a['threads'][0]['wall_end']<=p['wall_end']<=b['threads'][0]['wall_end']]
  identities=set(left)|set(right)|{key(p)for p in relevant}
  for k in sorted(identities):
   start=left.get(k);end=right.get(k);birth=[p for p in relevant if key(p)==k and p['exit']==0];exits=[p for p in relevant if key(p)==k and p['exit']==2];scope='whole_frame'
   if not start and len(birth)==1:start=birth[0];scope='born_between_cuts'
   if not end and len(exits)==1:end=exits[0];scope='exited_between_cuts'if scope=='whole_frame'else 'born_and_exited_between_cuts'
   if len(birth)>1 or len(exits)>1:start=None;end=None
   value=delta(start,end)if start and end else dict(valid=False,reasons=['missing_birth_exit_or_endpoint'],cpu_ns=None,cpu_ticks=None)
   threads.append(dict(identity=k,scope=scope,**value))
  wait_valid=not why and b['errors']==0;waits=[dict(type=n,exclusive_wall_ns=b['exclusive_wall_ns'][i],exclusive_cpu_ticks=b['exclusive_cpu_ticks'][i])for i,n in enumerate(KINDS)];main=next((t for t in threads if t['identity'][2]==-1),None)
  if main and main['valid']and wait_valid:
   if sum(v['exclusive_cpu_ticks']for v in waits)!=main['cpu_ticks']or sum(v['exclusive_wall_ns']for v in waits)!=main['wall_ns']:wait_valid=False;why.append('ledger_does_not_conserve_main_endpoint_delta')
  unattributed_cpu=(waits[0]['exclusive_cpu_ticks']if wait_valid else main['cpu_ticks'])if main and main['valid']else None
  unattributed_wall=(waits[0]['exclusive_wall_ns']if wait_valid else main['wall_ns'])if main and main['valid']else None
  result.append(dict(unattributed_main_cpu_ticks=unattributed_cpu,unattributed_main_wall_ns=unattributed_wall,begin=a['cut'],end=b['cut'],errors=why,threads=threads,waits_valid=wait_valid,wait_errors=b['errors'],waits=waits,known_thread_cpu_ns=sum(t['cpu_ns']for t in threads if t['valid']),observed_thread_coverage_complete=bool(threads)and not why and all(t['valid']for t in threads)))
 return dict(session=sessions[0]if len(sessions)==1 else None,joint_session_eligible=False,complete=len(closed)==1 and not closed[0]['loss'] and len(result)>=2 and all(f['waits_valid']and f['observed_thread_coverage_complete']for f in result),frames=result,closed=len(closed)==1,loss=closed[0]['loss']if len(closed)==1 else None,open_waits=closed[0]['open_waits']if len(closed)==1 else None,coverage='main + native guest thread slots + registered CP/pending/audio/input/aux roles. Unregistered driver/OS threads and uninstrumented waits are not accredited; non-wait or uncovered main time remains unattributed.',sampling='Same cut IDs, sequential kernel reads with per-thread wall bounds; no interpolation or simultaneous-snapshot claim.',wall_cpu_warning='Wait-call CPU and wall overlap thread/frame totals. Exclusive innermost wait categories only; inclusive durations remain in raw wait_boundary events.')
if __name__=='__main__':
 result=read(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(result,indent=2));print('frames',len(result['frames']),'loss',result['loss'])
