"""Recover committed sample blocks; an absent/failed footer is always partial."""
from pathlib import Path
import argparse,struct,json
p=argparse.ArgumentParser();p.add_argument('capture',type=Path);a=p.parse_args();b=a.capture.read_bytes()
fields='magic version record_size depth capacity hz owner guest_ns start_ns duration_ns actual_start_ns end_ns ticks missed count lost state reason'.split()
def meta(offset):return dict(zip(fields,struct.unpack_from('<18Q',b,offset)))
assert len(b)>=144,'failed capture: missing configuration header'
h=meta(0);assert h['magic']==0x32314650 and h['record_size']==72
pos=144;rows=[];footer=None
while pos+32<=len(b):
 if struct.unpack_from('<Q',b,pos)[0]==0x32314650:
  if pos+144==len(b):footer=meta(pos)
  break
 magic,index,count,size=struct.unpack_from('<4Q',b,pos)
 if magic!=0x424b4650 or index!=len(rows) or not 1<=count<=64 or size!=72:break
 end=pos+32+count*size
 if end+8>len(b) or struct.unpack_from('<Q',b,end)[0]!=0x454e4650:break
 rows+=list(struct.iter_unpack('<9Q',b[pos+32:end]));pos=end+8
complete=bool(footer and footer['state']==3 and footer['count']==len(rows) and not footer['lost'])
print(json.dumps(dict(configuration=h,final=footer,status='complete' if complete else 'partial_or_failed',committed_records=len(rows),meaning='logical guest wall occupancy including waits; not executed CPU per function; incomplete coverage'),indent=2))
