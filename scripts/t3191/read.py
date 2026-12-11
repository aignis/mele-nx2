"""T3187 original cut/lifetime/wait records -> T3188 whole-frame report.
python scripts/t3191/read.py TRACE.jsonl RESULT.json
No synthetic wait spans: consume measured exclusive bins and preserve clocks.
"""
import importlib.util,json,hashlib,sys
from pathlib import Path
p=Path(__file__).parents[1]/'t3187/read.py';s=importlib.util.spec_from_file_location('frame_wire',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def read(path,expected_frames=3):
 path=Path(path);raw=[json.loads(l) for l in path.read_text().splitlines()];base=m.read(path);cuts=[r for r in raw if r['kind']=='cut'];life=[r for r in raw if r['kind']=='lifetime'];rows=[]
 for c in cuts:
  keys=[(p['tid'],p['generation']) for p in c['threads']]
  if len(keys)!=len(set(keys)):raise ValueError('duplicate thread alias in cut')
 if len({c['cut'] for c in cuts})!=len(cuts):raise ValueError('duplicate cut')
 for frame in base['frames']:
  out=dict(frame=frame['begin'],begin_cut=frame['begin'],end_cut=frame['end'],complete=False,issues=list(frame['errors']),wall_ns=None,main_cpu_ns=None,wait_nonexecuting_ns={},unattributed_nonexecuting_ns=None,thread_cpu=[])
  keys=set()
  for t in frame['threads']:
   k=tuple(t['identity']);canonical=k[:2]
   if canonical in keys:raise ValueError('thread/CP duplicate attribution');
   keys.add(canonical)
   sources=[p for c in cuts if c['cut'] in (frame['begin'],frame['end']) for p in c['threads'] if m.key(p)==k]+[p for p in life if m.key(p)==k]
   frequencies=sorted({p['frequency'] for p in sources});handles=sorted({p['handle'] for p in sources})
   out['thread_cpu'].append(dict(identity=k,handles=handles,frequency_hz=frequencies,cpu_ticks=t['cpu_ticks'],cpu_ns=t['cpu_ns'],valid=t['valid'],coverage=t['scope'],whole_frame=t['scope']=='whole_frame',reasons=t['reasons'],query_uncertainty_ns=t.get('query_uncertainty_ns')))
   if not t['valid']:out['issues'].append('thread coverage invalid '+str(k))
  main=[t for t in out['thread_cpu'] if t['identity'][2]==-1]
  if len(main)!=1 or not main[0]['valid'] or len(main[0]['frequency_hz'])!=1:out['issues'].append('missing/invalid main endpoints')
  else:
   t=main[0];freq=t['frequency_hz'][0];original=next(t for t in frame['threads'] if t['identity'][2]==-1);out['wall_ns']=original['wall_ns'];out['main_cpu_ns']=t['cpu_ns'];out['frequency_hz']=freq
   out['unattributed_nonexecuting_ns']=out['wall_ns']-out['main_cpu_ns']
   out['unattributed_reason']='all main nonexecuting time; wait breakdown unavailable'
   if out['unattributed_nonexecuting_ns']<0:raise ValueError('main CPU exceeds frame wall')
   if frame['waits_valid'] and not frame['wait_errors'] and base['closed'] and not base['loss'] and not base['open_waits']:
    invalid_waits=[];raw_waits={}
    for w in frame['waits']:
     off=w['exclusive_wall_ns']-w['exclusive_cpu_ticks']*1000000000//freq
     raw_waits[w['type']]=off
     if off<0:invalid_waits.append(dict(type=w['type'],nonexecuting_ns=off,wall_ns=w['exclusive_wall_ns'],cpu_ticks=w['exclusive_cpu_ticks'],reason='wait CPU exceeds wall; non-atomic endpoints, no clamping'))
     if w['type']!='unattributed':out['wait_nonexecuting_ns'][w['type']]=off
    rest=out['wall_ns']-out['main_cpu_ns']-sum(out['wait_nonexecuting_ns'].values())
    out['raw_wait_nonexecuting_ns']=raw_waits
    if invalid_waits or rest<0:
     out['wait_nonexecuting_ns']=None;out['invalid_waits']=invalid_waits;out['issues'].append('inconsistent exclusive wait CPU/wall endpoints; breakdown unknown')
    else:
     out['unattributed_nonexecuting_ns']=rest
     out['unattributed_reason']='residual after covered exclusive waits'
   else:
    out['wait_nonexecuting_ns']=None
    out['issues'].append('invalid/lost exclusive wait ledger')
  if not base['closed'] or base['loss'] or base['open_waits']:out['issues'].append('capture incomplete/lost/open waits')
  thread_valid=all(t['valid'] for t in out['thread_cpu']) and bool(out['thread_cpu']) and base['closed'] and not base['loss']
  out['coverage']=dict(main=out['main_cpu_ns'] is not None,waits=out['wait_nonexecuting_ns'] is not None and out['main_cpu_ns'] is not None,threads=thread_valid,thread_scope='observed game registry only; unregistered threads not accredited')
  out['known_thread_cpu_ns']=sum(t['cpu_ns'] for t in out['thread_cpu'] if t['valid'])
  out['total_thread_cpu_ns']=out['known_thread_cpu_ns'] if thread_valid else None
  out['unknown_threads']=[t['identity'] for t in out['thread_cpu'] if not t['valid']]
  out['complete']=not out['issues'];rows.append(out)
 for i in range(expected_frames):
  if not any(r['begin_cut']==i and r['end_cut']==i+1 for r in rows):rows.append(dict(frame=i,begin_cut=i,end_cut=i+1,complete=False,coverage=dict(main=False,waits=False,threads=False),main_cpu_ns=None,wait_nonexecuting_ns=None,unattributed_nonexecuting_ns=None,total_thread_cpu_ns=None,issues=['missing real RV_FRAME endpoint or interval; no ticket-end substitution']))
 return dict(complete=bool(rows) and all(r['complete'] for r in rows),frames=rows,trace_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),source_raw=str(path),clock_origin='Absolute producer CPU/clock endpoints; physical or injected origin requires external session provenance',original_coverage=base['coverage'],sampling=base['sampling'],CP_identity='Preserve raw slot/role and binding_role records; reject duplicate tid/generation rather than counting a CP alias twice.',limits=['born/exited_between_cuts reports measured lifetime CPU, not an invented whole-frame delta.','Thread CPU may overlap main and is not added to frame wall.','Three measured frames require C0...C3; missing endpoints remain unknown.'])
if __name__=='__main__':
 r=read(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+'\n');print('complete',r['complete'])


