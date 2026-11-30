"""Read complete records from a 116 file; never silently accept an EOF."""
import argparse,json,re,struct
from pathlib import Path

def read(path):
 return decode(Path(path).read_bytes())

def decode(data,session=False):
 pos=0;rows=[];rings=[];ring=0
 def partial(offset,expected,reason):
  return dict(complete=False,recovered_records=len(rows),rings=rings,records=rows,
              partial=dict(offset=offset,ring=ring,available=len(data)-offset,expected=expected,reason=reason))
 end=data.find(b'\n',pos)
 if end<0:return partial(0,1,'missing text header')
 header=data[:end].decode('ascii',errors='replace');pos=end+1
 if not header.startswith('116 dump '):return partial(0,1,'invalid text header')
 sizes={}
 for i,name in [(1,'dispatch_bytes'),(2,'event_bytes'),(3,'command_bytes'),(4,'observation_bytes')]:
  field=re.search(name+r'=(\d+)',header)
  if not field or int(field.group(1))<8:return partial(0,end+1,'invalid record size in text header')
  sizes[i]=int(field.group(1))
 for ring in range(1,5):
  if len(data)-pos<32:return partial(pos,32,'incomplete ring header')
  kind,size,nxt,dropped=struct.unpack_from('<4Q',data,pos)
  if (kind,size)!=(ring,sizes[ring]):return partial(pos,32,'invalid ring header')
  info=dict(ring=ring,offset=pos,next=nxt,dropped=dropped,records=0,complete=False);rings.append(info);pos+=32
  while True:
   start=pos
   if len(data)-pos<16:return partial(start,16,'incomplete record tag or footer')
   kind,size=struct.unpack_from('<2Q',data,pos)
   if kind==ring|0x80000000:
    if size!=0:return partial(start,32,'invalid footer size')
    if len(data)-pos<32:return partial(start,32,'incomplete ring footer')
    _,_,busy,lost=struct.unpack_from('<4Q',data,pos);info.update(complete=True,busy=busy,dropped_final=lost);pos+=32;break
   if (kind,size)!=(ring,sizes[ring]):return partial(start,16,'invalid record tag')
   if len(data)-pos<16+size:return partial(start,16+size,'incomplete record body')
   serial=struct.unpack_from('<Q',data,pos+16)[0]
   rows.append(dict(ring=ring,offset=start,serial=serial,size=size));info['records']+=1;pos+=16+size
 if not session and pos!=len(data):return partial(pos,0,'trailing data')
 return dict(complete=True,recovered_records=len(rows),rings=rings,records=rows,offset=pos)
def read_session(path):
 data=Path(path).read_bytes();offset=0;snapshots=[]
 while offset<len(data):
  result=decode(data[offset:],session=True);result['session_offset']=offset;snapshots.append(result)
  if not result['complete']:break
  offset+=result['offset']
 return dict(complete=bool(snapshots) and all(s['complete'] for s in snapshots),snapshots=snapshots)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('path');a=p.parse_args();r=read_session(a.path);print(json.dumps(r,indent=2));raise SystemExit(0 if r['complete'] else 2)
