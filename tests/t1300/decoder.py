"""Strict v2/v3 profiler reader; v3 HLE is logical occupancy, never CPU."""
import struct,json,argparse
from pathlib import Path
META='magic version record_size depth capacity hz owner guest_ns start_ns duration_ns actual_start_ns end_ns ticks missed count lost state reason marker mark_rejected'.split()
SAMPLE='ns thread fiber generation function depth coverage lost overflows shim site hle_depth hle_lifetime hle_route wait_kind wait_known hle_known'.split()
def decode(data):
 if len(data)<16:raise ValueError('torn header')
 magic,version=struct.unpack_from('<2Q',data)
 if magic!=0x32314650 or version not in (2,3):raise ValueError('unsupported format')
 words=18 if version==2 else 20; size=words*8; record=72 if version==2 else 136
 def meta(pos):return dict(zip(META,struct.unpack_from('<'+'Q'*words,data,pos)))
 if len(data)<size:raise ValueError('torn header')
 h=meta(0);pos=size;rows=[];footer=None
 if h['record_size']!=record:raise ValueError('record ABI')
 while pos<len(data):
  if len(data)-pos>=8 and struct.unpack_from('<Q',data,pos)[0]==magic:
   if len(data)-pos!=size:raise ValueError('torn footer or trailing bytes')
   footer=meta(pos);pos+=size;break
  if len(data)-pos<32:raise ValueError('torn block')
  m,index,n,rs=struct.unpack_from('<4Q',data,pos);end=pos+32+n*rs
  if m!=0x424b4650 or index!=len(rows) or not 1<=n<=64 or rs!=record or len(rows)+n>h['capacity']:raise ValueError('block ABI')
  if len(data)<end+8 or struct.unpack_from('<Q',data,end)[0]!=0x454e4650:raise ValueError('uncommitted block')
  for v in struct.iter_unpack('<'+'Q'*(record//8),data[pos+32:end]):
   row=dict(zip(SAMPLE,v));rows.append(row)
   if version==3:
    if row['hle_known'] not in (0,1) or row['wait_known'] not in (0,1):raise ValueError('invalid HLE validity')
    if row['hle_known'] and (row['coverage']!=32 or not row['shim'] or not row['hle_depth']):raise ValueError('HLE outside HLE scope')
    if row['wait_known'] and (not row['hle_known'] or row['wait_kind']>=5):raise ValueError('invalid wait')
  pos=end+8
 previous=None
 for row in rows:
  if row['coverage'] not in (1,2,4,8,16,32,64,128,256) or row['depth']>h['depth'] or not 1<=row['fiber']<=64 or not row['generation']:raise ValueError('invalid sample identity or coverage')
  if row['coverage']==1 and (not row['function'] or not row['depth']):raise ValueError('invalid guest attribution')
  if row['coverage']!=1 and row['function']:raise ValueError('address outside guest attribution')
  if previous is not None and row['ns']<previous:raise ValueError('timestamp regression')
  previous=row['ns']
 if footer:
  if rows and footer['lost']<max(x['lost'] for x in rows):raise ValueError('loss counter regression')
  immutable=META[:8]+['duration_ns']
  if version==2:immutable+=['start_ns']
  if any(h[k]!=footer[k] for k in immutable) or footer['count']!=len(rows):raise ValueError('footer mismatch')
  start=footer['start_ns'];end=start+h['duration_ns']
  if rows and (not start or any(not start<=s['ns']<end for s in rows)):raise ValueError('sample outside window')
  if any(s['thread']!=h['owner'] for s in rows):raise ValueError('foreign owner')
  if footer['state']==3 and (footer['reason'] or footer['lost'] or footer['end_ns']<end):raise ValueError('invalid complete')
 return dict(version=version,header=h,footer=footer,complete=bool(footer and footer['state']==3),samples=rows,label='logical occupancy including waits; no CPU attribution')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('capture');a.add_argument('--out',required=True);args=a.parse_args()
 Path(args.out).write_text(json.dumps(decode(Path(args.capture).read_bytes()),indent=2)+'\n')
