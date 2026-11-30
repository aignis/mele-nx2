"""Decode the bounded T1520 stream; qualified identity only, no address-based matching."""
import argparse,json,struct
from pathlib import Path
FIELDS='uid address size bytes hash time_ns complete_ns tick frame epoch complete_frame kind reason hash_valid width height depth format type levels layers samples pitch tile bits array_mode bank alt_tile'.split()
FORMAT=struct.Struct('<11Q17I4x')
DESCRIPTOR='size width height depth format type levels layers samples pitch tile bits array_mode bank alt_tile'.split()
def equivalent(a,b):
 if not a['hash_valid'] or not b['hash_valid']:return 'indeterminate'
 return 'equivalent' if all(a[k]==b[k] for k in DESCRIPTOR+['hash']) else 'different'
def decode(path):
 data=Path(path).read_bytes();header,_,body=data.partition(b'\n')
 assert header.startswith(b'T1520 v1 ') and f'event_size={FORMAT.size}'.encode() in header
 events=[]
 while body and not body.startswith(b'\nEND '):
  if len(body)<FORMAT.size:return header.decode(),events,'truncated'
  event=dict(zip(FIELDS,FORMAT.unpack_from(body)));body=body[FORMAT.size:]
  if event['kind'] not in (1,2,3,4):raise ValueError('invalid event kind')
  events.append(event)
  if len(events)>16384:raise ValueError('file cap exceeded')
 return header.decode(),events,body.decode('ascii') if body else 'incomplete: no clean END'
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('capture');p.add_argument('--output',required=True);a=p.parse_args()
 header,events,status=decode(a.capture)
 # Keep all instances distinct. Matching fingerprints are only potential reuse evidence.
 evictions=[];matches=[]
 for e in sorted(events,key=lambda e:(e['epoch'],e['time_ns'])):
  if e['kind']==1:evictions.append(e)
  if e['kind']==2:
   for old in reversed(evictions):
    if old['epoch']==e['epoch'] and old['address']==e['address'] and old['uid']!=e['uid'] and old['time_ns']<=e['time_ns']:
     matches.append({'evicted_uid':old['uid'],'uploaded_uid':e['uid'],'identity':equivalent(old,e),'frame':e['frame'],'complete_frame':e['complete_frame'],'complete_ns':e['complete_ns']});break
 Path(a.output).write_text(json.dumps({'header':header,'status':status,'events':events,'address_candidates_only':matches},indent=2))
 print(f'{len(events)} events; {len(matches)} address candidates; {status.strip()}')
