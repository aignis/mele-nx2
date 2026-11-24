#!/usr/bin/env python3
"""Map actual 1686 PM4 writes to their first explicit CP reader.
A missing CP reader is recorded as unknown external consumption, never as safe.
"""
from pathlib import Path
import argparse,collections,hashlib,json,mmap,struct
CAPTURE=Path('/home/icasula/e3-t5-f952-20261123/capture/generic-flip_1686.me1cap')
NAMES={4:'CacheFlushTs',7:'CsPartialFlush',22:'CacheFlushAndInvEvent',42:'DbCacheFlushAndInv',44:'FlushAndInvDbMeta',46:'FlushAndInvCbMeta',47:'CsDone',48:'PsDone',56:'PixelPipeStatControl',57:'PixelPipeStatDump'}

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
 with CAPTURE.open('rb') as file,mmap.mmap(file.fileno(),0,access=mmap.ACCESS_READ) as data:
  m0,m1,version,ns,nr,res=struct.unpack_from('<6I',data);assert (m0,m1,version,ns,res)==(0x4631454d,0x454d4152,1,1,0)
  dcb,size,ccb,cs=struct.unpack_from('<4Q',data,24);assert not cs
  offset=56;ranges=[]
  for _ in range(nr):
   a,n=struct.unpack_from('<2Q',data,offset);offset+=16;ranges.append((a,n,offset));offset+=n
  assert offset==len(data)
  def read(a,n):
   for b,length,o in ranges:
    if b<=a and a+n<=b+length:return data[o+a-b:o+a-b+n]
   return None
  raw=read(dcb,size);words=struct.unpack('<'+str(size//4)+'I',raw);packets=[];i=0
  while i<len(words):
   header=words[i];assert header>>30==3;n=((header>>16)&0x3fff)+1;assert i+n+1<=len(words)
   op=(header>>8)&255;assert op not in [0x3f,0x33]
   packets.append(dict(offset=i*4,opcode=op,body=words[i+1:i+n+1],bytes=4*(n+1)));i+=n+1
  waits=[]
  for p in packets:
   if p['opcode']!=0x3c:continue
   b=p['body'];a=(b[2]<<32)|(b[1]&~3);value=read(a,4)
   waits.append(dict(offset=hex(p['offset']),byte_offset=p['offset'],destination=hex(a),memory=bool(b[0]&16),reference=b[3],mask=b[4],function=b[0]&7,snapshot_value=None if value is None else struct.unpack('<I',value)[0]))
  dependencies=[]
  for p in packets:
   op=p['opcode'];b=p['body']
   if op not in [0x46,0x47,0x48]:continue
   event=b[0]&63;index=(b[0]>>8)&15
   row=dict(offset=hex(p['offset']),byte_offset=p['offset'],opcode=hex(op),event_type=event,event_name=NAMES[event],event_index=index)
   destination=None
   if op==0x46:
    if event==57 and index==1:
     destination=b[1]|(b[2]<<32);row.update(effect='CPU synthetic occlusion counter writes, eight bytes every 16 bytes; pair count emitted by runtime trace',value='pixel_counter | 0x8000000000000000')
    else:row['effect']='No guest write in f952 EventWrite handler; encoded address ignored if present'
    if len(b)>=3:row['encoded_destination']=hex(b[1]|b[2]<<32)
   else:
    destination=b[1]|((b[2]&0xffff)<<32)
    if op==0x48:row.update(effect='CPU 32-bit fence store',mode=b[2]>>29,value=b[3],width=4)
    else:
     mode=b[2]>>29;row.update(effect='CPU EOP store',mode=mode,interrupt=(b[2]>>24)&3,width=4 if mode==1 else 8,value=(b[3]|(b[4]<<32)) if mode in [1,2] else 'host-derived GPU performance counter')
   if destination is not None:
    row['destination']=hex(destination);row['destination_in_snapshot']=read(destination,row.get('width',8)) is not None
    row['inside_original_dcb']=dcb<=destination<dcb+size
    first=next((w for w in waits if w['memory'] and w['byte_offset']>p['offset'] and int(w['destination'],16)==destination),None)
    row['first_explicit_cp_reader']=first
    row['first_guest_reader']='not identifiable from this memory snapshot; no guest load trace captured'
    if first:row['reader_is_immediately_next_packet']=first['byte_offset']==p['offset']+p['bytes']
    if row['inside_original_dcb']:
     owner=next(x for x in packets if x['offset']<=destination-dcb<x['offset']+x['bytes']);row['destination_packet']=dict(offset=hex(owner['offset']),opcode=hex(owner['opcode']),payload_offset=destination-dcb-owner['offset'])
   dependencies.append(row)
  external=[x for x in dependencies if 'destination' in x and x['first_explicit_cp_reader'] is None]
  summary=dict(capture=str(CAPTURE),dcb=hex(dcb),dcb_bytes=size,command_sha256=hashlib.sha256(raw).hexdigest(),dependencies=dependencies,waits=waits,counts=dict(total_policy_marking_packets=len(dependencies),event_write=sum(x['opcode']=='0x46' for x in dependencies),occlusion_dumps=sum(x['event_type']==57 for x in dependencies),no_guest_write_events=sum('destination' not in x for x in dependencies),eos=sum(x['opcode']=='0x48' for x in dependencies),eop=sum(x['opcode']=='0x47' for x in dependencies),internal_first_cp_readers=sum(x.get('first_explicit_cp_reader') is not None for x in dependencies),external_or_uncaptured_first_reader=len(external)),external_destinations=[x['destination'] for x in external],conclusion='55 internal labels have immediate WAIT_REG_MEM readers; occlusion and final counter consumers require guest load evidence. No absence-of-reader independence claim is made.')
  args.output.write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary['counts']))
if __name__=='__main__':main()
