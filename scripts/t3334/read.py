"""Lossless adapter of original joint-writer event rows; no event reconstruction."""
import json,hashlib
from pathlib import Path
def require(ok,message):
 if not ok:raise ValueError(message)
def read_events(rows):
 events=[r for r in rows if r.get('kind')=='capture_event'];foot=[r for r in rows if r.get('kind')=='event_close']
 require(len(foot)==1 and foot[0]['closed']is True and foot[0]['loss']==0,'original event stream missing/open/lost')
 require(len(events)==foot[0]['count']and [r['sequence']for r in events]==list(range(len(events))),'original event sequence gap/duplicate/reorder')
 require(all(r['event']in ('DONE','RV_FRAME')for r in events),'unknown original event type')
 require([r['cut']for r in events if r['event']=='RV_FRAME']==[r['cut']for r in rows if r['kind']=='cut'],'original event/native cuts differ')
 require(rows[-1]['kind']=='closed'and rows[-1]['loss']==0,'joint event source incomplete/lost')
 return [dict(kind=r['event'],sequence=r['sequence'],ticket=r['ticket'],cut=r['cut'])for r in events]
def extract(joint_trace,tickets_trace):
 paths=[Path(joint_trace),Path(tickets_trace)];rows=[json.loads(l)for l in paths[0].read_text().splitlines()];require(rows[0]['kind']=='identity','missing event root identity');identity=rows[0];receipt=json.loads(paths[1].read_text())
 require(receipt['capture_id']==identity['capture']and receipt['completed']==3,'event/ticket capture mismatch or incomplete')
 slots=receipt['tickets'];require(len(slots)==3 and all(r['done']and r['bindings']==r['expected_bindings']and r['bindings']>0 for r in slots),'original ticket receipt incomplete')
 events=read_events(rows);selected=[r['ticket']for r in slots];require(len(set(selected))==3 and all(t>0 for t in selected),'invalid original selected tickets');done=[r['ticket']for r in events if r['kind']=='DONE'];require(len(done)==3 and set(done)==set(selected),'missing/duplicate/foreign original DONE')
 return dict(identity=identity,selected_tickets=selected,events=events,sources=[dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())for p in paths],adapter='T3334 original writer rows only')
