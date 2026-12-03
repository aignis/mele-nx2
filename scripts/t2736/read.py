"""Standalone V3 CP diagnostic reader. Does not change or relax E2's V2 reader."""
from pathlib import Path
import struct,hashlib,json,sys
NAMES={1:'SEND',2:'OWN',3:'BIND',4:'ENTER',5:'LEAVE',6:'STREAM',7:'PACKET',8:'EDGE',9:'CPU_WRITE',10:'GPU_RECORD',11:'CP_DONE',12:'FRAME',13:'ERROR',14:'END',15:'EXTERNAL_ROOT'}
def read(path):
 data=Path(path).read_bytes();assert len(data)>=128 and data[:7]==b'ME1CPv3' and struct.unpack_from('<I',data,8)[0]==3,'bad V3 header'
 pos=128;seq=0;events=[];groups={};end=None;errors=[]
 while pos<len(data):
  if len(data)-pos<160:errors.append('TRUNCATED_RECORD_HEADER');break
  h=data[pos:pos+160];kind,route=struct.unpack_from('<II',h);v=struct.unpack_from('<14Q',h,8);s,id,epoch,source,task,stream,ticket,address,va,count,aux,offset,total,n=v
  if s!=seq+1:errors.append('SEQUENCE_GAP')
  if kind not in NAMES or n>65536 or pos+160+n>len(data):errors.append('BAD_HEADER_OR_TRUNCATED_PAYLOAD');break
  payload=data[pos+160:pos+160+n]
  if hashlib.sha256(payload).digest()!=h[128:160]:errors.append('PAYLOAD_HASH_MISMATCH');break
  if kind==14:
   assert n==128 and payload[96:128]==hashlib.sha256(data[:pos]).digest(),'prefix hash mismatch'
   why,enqueued,written,dropped,ids,frames=struct.unpack_from('<6Q',payload);end=dict(reason=why,name=payload[48:96].split(b'\0')[0].decode(),enqueued=enqueued,written=written,dropped=dropped,event_ids=ids,frames=frames)
   if enqueued!=seq or written!=seq or dropped:errors.append('MISSING_OR_DISCARDED_CHUNKS')
   if why:errors.append('CAPTURE_FAILED:'+end['name'])
  else:
   meta=dict(kind=NAMES[kind],seq=s,event_id=id,epoch=epoch,source=source or None,task=task or None,stream=stream or None,ticket=ticket or None,address=address or None,guest_va=va if kind in [1,2,8] else None,count=count,route=route,aux=aux)
   g=groups.setdefault(id,dict(meta=meta,total=total,bytes=bytearray()))
   assert offset==len(g['bytes']) and total==g['total'],'noncontiguous event fragments'
   assert all(g['meta'][k]==meta[k] for k in meta if k!='seq'),'metadata changed across fragments'
   g['bytes']+=payload
   if len(g['bytes'])==total:
    e=g['meta'];e['payload_hex']=g['bytes'].hex();events.append(e);del groups[id]
  seq=s;pos+=160+n
  if end:
   assert pos==len(data),'bytes after END';break
 if not end:errors.append('OPEN_INCOMPLETE:process_interruption_or_IO_failure')
 if groups:errors.append('INCOMPLETE_EVENT_GROUPS')
 owned={};sent={};roots={};bound={};streams={};edges=[];versioned=[];last_packet={};queues={}
 for e in events:
  k=e['kind'];src,task=e['source'],e['task'];key=(src,task)
  if k=='SEND':sent[e['stream'],e['aux']]=e
  if k=='OWN':
   r=sent.get((e['stream'],e['aux']));owned[e['address'],e['route']]=dict(send=r,own=e)
  if k=='EXTERNAL_ROOT':
   roots[src,task,e['address'],e['route']]=dict(send=e,own=e)
  if k=='BIND':
   bound[key]=dict(ticket=e['ticket'],queue=src,task_version=e['seq'])
   if e['address']:roots[src,task,e['address'],e['route']]=owned.get((e['address'],e['route']))
  if k=='ENTER':queues[key]=e['route']
  if k=='EDGE':edges.append(e)
  if k=='STREAM':
   root=roots.get((src,task,e['address'],e['route']));parent=None
   if not root:
    parent=next((x for x in reversed(edges)if x['source']==src and x['task']==task and x['address']==e['address'] and x['route']==e['route']),None)
   ancestor=streams.get((src,task,parent['stream'])) if parent else None
   path=ancestor['path']+[e['stream']] if ancestor else [e['stream']]
   root_identity=dict(send_version=root['send']['seq']if root['send']else None,owned_version=root['own']['seq']) if root else None
   streams[src,task,e['stream']]=dict(base=e['address'],root=root_identity,parent=parent,version=e['seq'],path=path,guest_va=root['own']['guest_va'] if root else parent['guest_va'] if parent else None)
   if root is None and parent is None:errors.append('UNRESOLVED_STREAM:'+str(e['seq']))
  if k in ['PACKET','CPU_WRITE','GPU_RECORD']:
   e['binding']=dict(bound[key],queue_id=queues.get(key)) if key in bound else None;e['stream_version']=streams.get((src,task,e['stream']));e['consumption_version']=e['seq'];e['effective_packet_version']=last_packet.get((src,task,e['stream']));versioned.append(e)
   if k=='PACKET':
    last_packet[src,task,e['stream']]=e['seq']
    st=e['stream_version'];e['packet_guest_va']=st['guest_va']+e['address']-st['base'] if st and st['guest_va'] is not None and st['base']<=e['address'] else None
   if e['binding'] is None:errors.append('UNBOUND_CONSUMPTION:'+str(e['seq']))
   if k=='PACKET' and e['stream_version'] is None:errors.append('UNKNOWN_PACKET_STREAM:'+str(e['seq']))
 return dict(format='ME1CPv3',scope='CP_DIAGNOSTIC_ONLY_NO_VULKAN_REPLAY',end=end,errors=errors,events=events,versions=versioned,accepted_diagnostic_prefix=end is not None and not errors)
if __name__=='__main__':
 result=read(sys.argv[1]);out=Path(sys.argv[2])if len(sys.argv)>2 else None
 if out:out.write_text(json.dumps(result,indent=2)+'\n')
 else:print(json.dumps(dict(scope=result['scope'],end=result['end'],errors=result['errors'],events=len(result['events'])),indent=2))
