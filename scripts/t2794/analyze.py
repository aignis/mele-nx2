"""Read-only CP partial audit using pinned T2755/T2793 consumers."""
from pathlib import Path
import argparse,collections,hashlib,json,struct,subprocess,types
PINS={'reader':('ed998905c36d247f1493672285308a901796c195','scripts/t2736/read.py'),'temporal':('f9fd7bc8a98b2be4eff6fdda770a5cdf5b2cbfeb','scripts/t2755/consume.py'),'native':('3ddd3efefa001c711074e904d462fed58b8031ae','scripts/t2793/consume.py')}
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--handoff',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--decoder',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 h=json.loads(a.handoff.read_text());row=h['capture_files'][0];capture=Path(row['local']);before=capture.read_bytes();sha=lambda b:hashlib.sha256(b).hexdigest();assert len(before)==row['bytes'] and sha(before)==row['sha256']
 mods={};identities={}
 for name,(pin,path) in PINS.items():
  b=subprocess.check_output(['git','-C',str(a.repo),'show',pin+':'+path]);m=types.ModuleType(name);exec(compile(b,path,'exec'),m.__dict__);mods[name]=m;identities[name]=dict(commit=pin,path=path,sha256=sha(b))
 doc=mods['reader'].read(capture);(a.output/'reader.json').write_text(json.dumps(doc,indent=2)+'\n')
 outcomes={}
 sink=mods['temporal'].Journal()
 try:outcomes['T2755']=mods['temporal'].consume(capture,sink,a.repo)
 except ValueError as e:outcomes['T2755']=dict(status='REJECTED',reason=str(e),dispatched=len(sink.records))
 try:outcomes['T2793']=mods['native'].run(capture,a.repo,a.decoder)
 except ValueError as e:outcomes['T2793']=dict(status='REJECTED',reason=str(e))
 # Inspect wire records without trimming, repairing, appending END or dispatching a prefix.
 pos=128;wire=[];cut=None
 while pos<len(before):
  if len(before)-pos<160:cut=dict(offset=pos,remaining=len(before)-pos,reason='TRUNCATED_RECORD_HEADER');break
  header=before[pos:pos+160];kind,route=struct.unpack_from('<II',header);v=struct.unpack_from('<14Q',header,8);seq,event,epoch,source,task,stream,ticket,address,va,count,aux,offset,total,n=v
  if pos+160+n>len(before):cut=dict(offset=pos,remaining=len(before)-pos,reason='TRUNCATED_PAYLOAD',declared_payload_bytes=n);break
  payload=before[pos+160:pos+160+n];assert sha(payload)==header[128:160].hex();assert struct.unpack_from('<Q',header,120)[0]==1
  wire.append(dict(offset=pos,end=pos+160+n,kind=mods['reader'].NAMES.get(kind,str(kind)),seq=seq,event_id=event,payload_bytes=n,fragment_offset=offset,event_payload_bytes=total))
  pos+=160+n
 if cut is None:cut=dict(offset=pos,remaining=len(before)-pos,reason='EOF_AT_RECORD_BOUNDARY_WITHOUT_END' if doc['end'] is None else ('END_CAPTURE_FAILURE' if doc['end']['reason'] else 'END'))
 events=doc['events'];counts=collections.Counter(e['kind'] for e in events);packets=[e for e in events if e['kind']=='PACKET'];streams={};active=set();completed=[];issues=[]
 for e in events:
  key=(e['source'],e['task']);k=e['kind']
  if k=='ENTER':active.add(key)
  if k=='STREAM':streams[key+(e['stream'],e['seq'])]=dict(declared_words=e['count'],observed_words=0,stream=e['stream'],source=e['source'],task=e['task'],version=e['seq'])
  if k=='PACKET':
   st=e['stream_version'];binding=e['binding'];raw=bytes.fromhex(e['payload_hex'])
   if not st or not binding:issues.append(dict(seq=e['seq'],reason='missing_stream_or_binding'));continue
   sk=key+(e['stream'],st['version']);s=streams[sk]
   if e['address']!=st['base']+4*s['observed_words']:issues.append(dict(seq=e['seq'],reason='packet_gap'))
   s['observed_words']+=e['count']
   if len(raw)!=4*e['count']:issues.append(dict(seq=e['seq'],reason='packet_payload_length'))
  if k=='LEAVE':active.discard(key);completed.append(e)
 # Additional diagnostics on complete observations; never override consumer rejection.
 byseq={e['seq']:e for e in events};version_issues=[]
 for e in doc['versions']:
  st=e['stream_version'];b=e['binding']
  if not st or not b:version_issues.append([e['seq'],'missing_binding_or_stream']);continue
  root=st['root'];parent=st['parent']
  if root:
   send=byseq.get(root['send_version']);own=byseq.get(root['owned_version'])
   if not send or not own or not(send['seq']<=own['seq']<st['version']<e['seq']) or send['count']!=own['count'] or own['count']!=streams[(e['source'],e['task'],e['stream'],st['version'])]['declared_words'] or send['route']!=own['route'] or own['route']!=e['route']:version_issues.append([e['seq'],'root_version_mismatch'])
  elif parent is None:version_issues.append([e['seq'],'missing_root_and_parent'])
  if not(b['task_version']<st['version']<e['seq']) or b['queue']!=e['source'] or b['queue_id']!=e['route'] or e['consumption_version']!=e['seq']:version_issues.append([e['seq'],'binding_version_mismatch'])
  if e['kind']!='PACKET':
   producer=byseq.get(e['effective_packet_version'])
   if not producer or producer['stream']!=e['stream'] or producer['task']!=e['task'] or producer['seq']>=e['seq']:version_issues.append([e['seq'],'producer_version_mismatch'])
 # Reuse the already built T2793 executable only for isolated complete headers.
 decoder=a.decoder;decoder_hash=sha(decoder.read_bytes());assert decoder_hash=='533790672f02dc85017a8c8752a3e13853b31a797dbe7afc05514b331341c8fc'
 wire_input=''.join(str(int.from_bytes(bytes.fromhex(e['payload_hex'])[:4],'little'))+' '+str(e['count'])+'\n' for e in packets)
 import os
 cmd=['wsl','-d','Ubuntu','--','/mnt/v/masseffect/me1-sw2/out/t2793/native/decode'] if os.name=='nt' else [str(decoder)]
 decoded=subprocess.run(cmd,input=wire_input,text=True,capture_output=True,check=True);rows=[list(map(int,l.split())) for l in decoded.stdout.splitlines()];assert len(rows)==len(packets)
 (a.output/'isolated-native-headers.json').write_text(json.dumps(dict(scope='ISOLATED_HEADERS_ONLY_REJECTED_CAPTURE',decoder_sha256=decoder_hash,command=cmd,headers=[dict(seq=e['seq'],type=d[0],words=d[1],opcode=d[2]) for e,d in zip(packets,rows)]),indent=2)+'\n')
 timing=dict(measurable_intervals=[],reason='V3 records contain sequence/order, not per-event timestamps; +120 is schema version 1, not time.',missing_for_75ms='Comparable CP task/ticket start and completion timestamps with clock scale and profiler frame/window correlation; representative completed windows, diagnostic overhead accounted for.',header_decode_timing='Not measured and cannot represent renderer cost')
 (a.output/'wire-records.json').write_text(json.dumps(wire,indent=2)+'\n')
 result=dict(task='T2794',capture=dict(path=str(capture),bytes=len(before),sha256=sha(before),nro_sha256=h['sha256'],build=h['build']),source_identities=identities,header=dict(source_commit=before[48:88].split(b'\0')[0].decode(),budget=struct.unpack_from('<Q',before,32)[0],queue_cells=struct.unpack_from('<Q',before,40)[0]),timing=timing,version_issues=version_issues,isolated_native_headers=len(rows),consumers=outcomes,reader_errors=doc['errors'],end=doc['end'],payload_hashes_verified=len(wire),end_prefix_hash_verified=doc['end'] is not None,wire_records=len(wire),complete_events=len(events),counts=dict(counts),cut=cut,last_wire=wire[-1] if wire else None,last_event=events[-1] if events else None,wire_sequence_contiguous=all(r['seq']==i+1 for i,r in enumerate(wire)),epochs=sorted(set(e['epoch'] for e in events)),tickets=sorted(set(e['ticket'] for e in events if e['ticket'] is not None)),bindings=[e for e in events if e['kind']=='BIND'],open_tasks=list(active),completed_tasks=len(completed),streams=list(streams.values()),packet_issues=issues,versioned_observations=doc['versions'],limits=['Original partial retained unchanged; no fabricated END or accepted prefix.','Strict consumers reject capture failure before native decoding or backend dispatch; isolated headers are diagnostic only.','No renderer/backend timing attribution to header decoding.'])
 assert capture.read_bytes()==before
 (a.output/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k] for k in ['wire_records','complete_events','counts','cut','reader_errors','consumers','open_tasks','completed_tasks','packet_issues']}))
if __name__=='__main__':main()
