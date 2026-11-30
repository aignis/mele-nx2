"""Decode116 binary journal into JSON lines on the host; never run in dispatch."""
import argparse,json,struct
RESOURCE=['kind','handle','generation','parent','offset','size','address','last','current','completed','parent_generation','extent']
DISPATCH=['serial','tick','completed','pipeline','shader','indirect','x','y','z','count','flags','push_size']
def resource(data,pos):return dict(zip(RESOURCE,struct.unpack_from('<12Q',data,pos)))
def decode(path):
 with path.open('rb') as f:
  while True:
   header=f.readline()
   if not header:return
   assert header.startswith(b'116 dump hook='),header
   yield dict(record='dump',header=header.decode().rstrip())
   for kind in [1,2]:
    k,size,next_seq,dropped=struct.unpack('<4Q',f.read(32));assert k==kind
    yield dict(record='ring',kind=k,size=size,next=next_seq,dropped=dropped)
    while True:
     tag,length=struct.unpack('<2Q',f.read(16))
     if tag==kind|0x80000000:
      busy,final_dropped=struct.unpack('<2Q',f.read(16));yield dict(record='footer',kind=kind,busy=busy,dropped=final_dropped);break
     assert tag==kind and length==size
     row=f.read(size);assert len(row)==size
     if kind==1:
      assert size==35264,size
      d=dict(zip(DISPATCH,struct.unpack_from('<12Q',row)));d.update(record='dispatch',arguments=resource(row,96),push_hex=row[192:192+min(d['push_size'],256)].hex(),bindings=[])
      assert d['count']<=256
      for i in range(d['count']):
       p=448+i*136;b=dict(zip(['binding','element','type','layout','sampler'],struct.unpack_from('<5Q',row,p)));b['resource']=resource(row,p+40);d['bindings'].append(b)
     else:
      assert size==120,size
      serial,action=struct.unpack_from('<2Q',row);d=dict(record='event',serial=serial,action=action,resource=resource(row,16),flags=struct.unpack_from('<Q',row,112)[0])
     yield d
def main():
 from pathlib import Path
 ap=argparse.ArgumentParser();ap.add_argument('file',type=Path);a=ap.parse_args()
 for r in decode(a.file):print(json.dumps(r))
if __name__=='__main__':main()
