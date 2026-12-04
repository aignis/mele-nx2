"""Read exact main CPU cut deltas; preserve ambiguous present/ticket relations."""
import argparse,json,hashlib
from pathlib import Path
def analyze(path):
 rows=[json.loads(l)for l in Path(path).read_text().splitlines()];cuts=[r for r in rows if r.get('kind')=='cut'];presents=[r for r in rows if r.get('kind')=='present'];closed=[r for r in rows if r.get('kind')=='closed'];errors=[];intervals=[];associations=[]
 if len(closed)!=1:errors.append('missing_or_duplicate_close')
 elif any(closed[0].get(k,1) for k in ['loss','pending','unassigned_admissions','unassigned_overflow']):errors.append('loss_or_open_tail')
 keys=[(p['generation'],p['present_id'])for p in presents]
 if len(keys)!=len(set(keys)):errors.append('duplicate_present_identity')
 for p in presents:
  why=[]
  if p['state']!=1:why.append('invalid_present_state')
  if p['admitted_overflow']or p['waited_overflow']:why.append('ticket_overflow')
  if not p['generation']or not p['present_id']:why.append('unknown_present_identity')
  if any(t<=0 for t in p['admitted']+p['waited']):why.append('unknown_ticket')
  if not set(p['waited'])<=set(p['admitted']):why.append('waited_ticket_not_in_admissions')
  associations.append(dict(generation=p['generation'],present_id=p['present_id'],admitted=p['admitted'],waited=p['waited'],eligible=not why,reasons=why))
 for a,b in zip(cuts,cuts[1:]):
  why=[];join=[]
  if not a['capture']or a['capture']!=b['capture']or b['cut']!=a['cut']+1:why.append('capture_or_cut_discontinuity')
  if a['rc']or b['rc']:why.append('read_error')
  if not a['handle']or a['handle']!=b['handle']:why.append('handle_changed_or_missing')
  if not a['frequency']or a['frequency']!=b['frequency']:why.append('frequency_changed_or_missing')
  if b['ticks']<a['ticks']or b['wall_ns']<=a['wall_ns']:why.append('nonmonotonic_endpoint')
  if a['generation']!=b['generation']:join.append('publication_generation_changed')
  for c in [a,b]:
   if not c['pending']:join.append('open_present_edge');continue
   if (c['pending_generation'],c['pending_id'])not in keys:join.append('missing_pending_present')
   if c['pending_generation']!=c['generation']or c['pending_id']!=c['present_id']+1:join.append('ambiguous_present_publication_relation')
  intervals.append(dict(begin_cut=a['cut'],end_cut=b['cut'],handle=a['handle'],frequency=a['frequency'],cpu_ticks=None if why else b['ticks']-a['ticks'],cpu_ns=None if why else (b['ticks']-a['ticks'])*1000000000//a['frequency'],wall_ns=None if why else b['wall_ns']-a['wall_ns'],eligible=not why,reasons=why,association_eligible=not join,association_reasons=sorted(set(join))))
 # Capture contract: every cut is real; no synthesized C0 or inferred tail.
 if len(cuts)<4:errors.append('missing_C0_to_C3')
 if [c['cut'] for c in cuts]!=list(range(len(cuts))):errors.append('cut_sequence_not_from_C0')
 seen_admissions=set()
 for p in presents:
  if len(p['admitted'])!=len(set(p['admitted'])):errors.append('duplicate_admission_in_present')
  if seen_admissions.intersection(p['admitted']):errors.append('duplicate_admission_across_presents')
  seen_admissions.update(p['admitted'])
  if len(p['waited'])!=len(set(p['waited'])):errors.append('duplicate_wait_in_present')
 if len(closed)==1:
  tail=closed[0];done=tail.get('done3_cut_count')
  if tail.get('required_cuts')!=4 or tail.get('cut_count')!=len(cuts):errors.append('missing_or_invalid_cut_contract')
  if type(done)is not int or done<0 or done>=len(cuts) or tail.get('post_done_cut')is not True:errors.append('missing_post_third_DONE_cut')
 if len(cuts)<2:errors.append('missing_endpoints')
 return dict(status='COMPLETE' if not errors and all(i['eligible']and i['association_eligible'] for i in intervals)and all(p['eligible'] for p in associations)else 'INCOMPLETE_OR_AMBIGUOUS',trace_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),errors=errors,intervals=intervals,presentations=associations,scope='Main thread CPU between actual consecutive RV_FRAME cuts. Wall/CP/waits overlap; do not sum. No integer-ID equivalence inferred.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('trace',type=Path);p.add_argument('output',type=Path);a=p.parse_args();r=analyze(a.trace);a.output.write_text(json.dumps(r,indent=2));print(r['status']);raise SystemExit(0 if r['status']=='COMPLETE'else 2)
