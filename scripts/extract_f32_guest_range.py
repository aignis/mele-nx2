"""Export one bounded guest range from a ME1FRAME capture; no pointer rewriting."""
import argparse,hashlib,json,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--guest',type=lambda s:int(s,0),required=True);p.add_argument('--size',type=lambda s:int(s,0),required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
if a.guest<0 or a.size<=0 or a.guest+a.size>2**64:raise ValueError('invalid range')
with a.capture.open('rb') as f:
 magic,version,submits,ranges,reserved=struct.unpack('<8s4I',f.read(24))
 if magic!=b'ME1FRAME' or version!=1 or reserved:raise ValueError('capture header')
 f.seek(24+submits*32)
 for _ in range(ranges):
  base,size=struct.unpack('<QQ',f.read(16));offset=f.tell()
  if a.guest>=base and a.size<=size and a.guest-base<=size-a.size:
   f.seek(offset+a.guest-base);data=f.read(a.size)
   if len(data)!=a.size:raise ValueError('truncated range')
   a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_bytes(data)
   m={'capture':str(a.capture),'guest':hex(a.guest),'size':a.size,'file_offset':offset+a.guest-base,'sha256':hashlib.sha256(data).hexdigest(),'kind':'CPU guest backing; not GPU draw82 frontier'}
   a.out.with_suffix(a.out.suffix+'.json').write_text(json.dumps(m,indent=2)+'\n');print(json.dumps(m));break
  f.seek(offset+size)
 else:raise ValueError('range not captured')
