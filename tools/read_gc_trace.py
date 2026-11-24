#!/usr/bin/env python3
"""Read the version-1 E2 trace envelope. E3 owns payload schemas and GC policy."""
import argparse,collections,json,struct,zlib
FILE=struct.Struct('<8sII32s32sQQII20sI')
RECORD=struct.Struct('<IHHIIQQQII')
STATUS_NAMES='attempted accepted written dropped_busy dropped_queue dropped_budget dropped_invalid dropped_unavailable write_failed bytes_accepted bytes_written queued last_errno flushes fsync_errors final'.split()
STATUS_KIND=0xffffff00
class TraceError(ValueError):pass
def iter_trace(path,allow_incomplete=False):
 active=False;final=False;seen=set()
 with open(path,'rb') as stream:
  while True:
   prefix=stream.read(8)
   if not prefix:break
   if prefix==b'LIFT5B01':
    if active and not final and not allow_incomplete:raise TraceError('previous session has no terminal status')
    raw=prefix+stream.read(FILE.size-8)
    if len(raw)!=FILE.size:raise TraceError('truncated file header')
    magic,version,size,build,run,tick,budget,maximum,slots,reserved,crc=FILE.unpack(raw)
    if version!=1 or size!=128 or crc!=zlib.crc32(raw[:124]) or reserved!=bytes(20):raise TraceError('invalid file header/version/CRC')
    active=True;final=False;seen=set()
    yield {'header':True,'build':build.decode('ascii'),'run':run.decode('ascii'),'tick_ns':tick,'budget':budget,'max_payload':maximum,'queue_slots':slots}
    continue
   if not active:raise TraceError('missing session header')
   raw=prefix+stream.read(RECORD.size-8)
   if len(raw)!=RECORD.size:raise TraceError('truncated record header')
   magic,version,size,kind,length,seq,submit,tick,crc,flags=RECORD.unpack(raw)
   if magic!=0x35425254 or version!=1 or size!=48 or flags or length>maximum:raise TraceError('invalid record header')
   payload=stream.read(length)
   if len(payload)!=length:raise TraceError('truncated payload')
   if zlib.crc32(payload,zlib.crc32(raw[:40]))!=crc:raise TraceError('record CRC mismatch')
   if final:raise TraceError('record after terminal status')
   item={'kind':kind,'seq':seq,'submit':submit,'tick_ns':tick,'payload':payload}
   if kind==STATUS_KIND:
    if length!=128 or seq or submit:raise TraceError('invalid status record')
    item['status']=dict(zip(STATUS_NAMES,struct.unpack('<16Q',payload)));final=bool(item['status']['final'])
   else:
    if not kind or kind>=STATUS_KIND or not seq or seq in seen:raise TraceError('invalid/duplicate event sequence')
    seen.add(seq)
   yield item
 if not active:raise TraceError('empty trace')
 if active and not final and not allow_incomplete:raise TraceError('no terminal status; trace is incomplete')
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('trace');parser.add_argument('--allow-incomplete',action='store_true');args=parser.parse_args()
 counts=collections.Counter();statuses=[];headers=[]
 for item in iter_trace(args.trace,args.allow_incomplete):
  if item.get('header'):headers.append(item)
  elif 'status' in item:statuses.append(item['status'])
  else:counts[item['kind']]+=1
 print(json.dumps({'headers':headers,'event_counts':dict(counts),'statuses':statuses},indent=2))
if __name__=='__main__':main()
