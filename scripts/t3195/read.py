"""Final-bank gate: original ordered DONE/RV_FRAME event records, not ticket end as cut."""
def tail(data):
 events=data['events'];done=[];cuts=[];seen=set()
 for e in events:
  if type(e['sequence']) is not int or e['sequence'] in seen:raise ValueError('duplicate/invalid event sequence')
  seen.add(e['sequence'])
  if e['kind']=='DONE' and e['ticket'] in data['selected_tickets'] and e['ticket'] not in [x['ticket'] for x in done]:done.append(e)
  if e['kind']=='RV_FRAME':cuts.append(e)
 if [e['sequence'] for e in events]!=sorted(seen):raise ValueError('unordered producer events')
 if len(data['selected_tickets'])!=3 or len(set(data['selected_tickets']))!=3 or len(done)!=3:raise ValueError('three completed selected tickets required')
 final=max(e['sequence'] for e in done)
 if not any(c['sequence']>final for c in cuts):raise ValueError('missing RV_FRAME after third DONE')
 if [c['cut'] for c in cuts]!=[0,1,2,3]:raise ValueError('three whole frames require C0...C3')
 return dict(valid=True,third_done_sequence=final,last_cut_sequence=cuts[-1]['sequence'],joint_close_validated=False)
