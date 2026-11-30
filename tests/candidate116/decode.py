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
   modern=b'command_bytes=' in header
   for kind in ([1,2,3,4] if modern else [1,2]):
    k,size,next_seq,dropped=struct.unpack('<4Q',f.read(32));assert k==kind
    yield dict(record='ring',kind=k,size=size,next=next_seq,dropped=dropped)
    while True:
     tag,length=struct.unpack('<2Q',f.read(16))
     if tag==kind|0x80000000:
      busy,final_dropped=struct.unpack('<2Q',f.read(16));yield dict(record='footer',kind=kind,busy=busy,dropped=final_dropped);break
     assert tag==kind and length==size
     row=f.read(size);assert len(row)==size
     if kind==1:
      assert size in (35264,35272),size
      d=dict(zip(DISPATCH,struct.unpack_from('<12Q',row)));d.update(record='dispatch',arguments=resource(row,96),push_hex=row[192:192+min(d['push_size'],256)].hex(),bindings=[])
      assert d['count']<=256
      for i in range(d['count']):
       p=448+i*136;b=dict(zip(['binding','element','type','layout','sampler'],struct.unpack_from('<5Q',row,p)));b['resource']=resource(row,p+40);d['bindings'].append(b)
      if size==35272:d['cpu_ns']=struct.unpack_from('<Q',row,35264)[0]
     elif kind==2:
      assert size in (120,128),size
      serial,action=struct.unpack_from('<2Q',row);d=dict(record='event',serial=serial,action=action,resource=resource(row,16),flags=struct.unpack_from('<Q',row,112)[0])
      if size==128:d['cpu_ns']=struct.unpack_from('<Q',row,120)[0]
     elif kind==3:
      assert size==376,size
      d=dict(zip(['serial','cpu_ns','tick','completed','opcode','flags','bytes'],struct.unpack_from('<7Q',row)))
      d.update(record='command',src=resource(row,56),dst=resource(row,152),parameters_hex=row[248:248+min(d['bytes'],128)].hex())
     else:
      assert size==32,size
      d=dict(zip(['serial','tick','cpu_ns','source'],struct.unpack('<4Q',row)));d['record']='completed_observation'
     yield d
def main():
 from pathlib import Path
 ap=argparse.ArgumentParser();ap.add_argument('file',type=Path);ap.add_argument('--summary',action='store_true');a=ap.parse_args()
 stats={};dump=0
 for r in decode(a.file):
  if not a.summary:print(json.dumps(r));continue
  if r['record']=='dump':dump+=1
  if 'cpu_ns' not in r:continue
  key=(dump,r['record']);v=stats.setdefault(key,dict(rows=0,min_ns=r['cpu_ns'],max_ns=r['cpu_ns']))
  v['rows']+=1;v['min_ns']=min(v['min_ns'],r['cpu_ns']);v['max_ns']=max(v['max_ns'],r['cpu_ns'])
 if a.summary:
  for (dump,kind),v in stats.items():print(json.dumps(dict(dump=dump,record=kind,**v,span_seconds=(v['max_ns']-v['min_ns'])/1e9,loader2='NOT IDENTIFIED BY DECODER')))
if __name__=='__main__':main()
