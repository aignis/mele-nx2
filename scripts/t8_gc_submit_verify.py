"""Validate submit ABI, join VMA abort, terminal drain and saturated-queue fallback."""
from pathlib import Path
import sys,json,re,struct,hashlib
p=Path(__file__).resolve().parents[1];sys.path.insert(0,str(p/"tools"))
from read_gc_trace import iter_trace
from decode_gc_submit import decode
root=Path(sys.argv[1]);results={}
for case in ["normal","abort","abort-full"]:
 d=root/case;rows=list(iter_trace(d/"trace.bin"));events=[r for r in rows if "kind" in r and "status" not in r]
 status=[r["status"] for r in rows if "status" in r][-1]
 vuids=set(re.findall(r'VUID-[A-Za-z0-9-]+',(root/(case+'.log')).read_text()))
 assert vuids <= {'VUID-VkDeviceCreateInfo-pNext-pNext'}, vuids
 assert status['final']==1 and status['queued']==0 and status['fsync_errors']==0 and status['write_failed']==0
 if case=='normal':
  assert status['attempted']==status['accepted']==status['written']==len(events)
  samples=[decode(r) for r in events if r['kind']==14]
  assert len(samples)==33;s=samples[0]
  assert [x["submit"] for x in samples]==list(range(33))
  assert samples[-1]["age_sample_submit"]==32 and samples[-1]["age_bytes"]==[65536,19333120,0,0,0]
  for x in samples[1:]:assert x["evicted_bytes"]==x["omitted_bytes"]==x["dma_marked_count"]==0
  assert s['submit']==s['age_sample_submit']==0 and s['age_period_submits']==32
  assert s['age_bytes']==[19431424,0,0,0,0]
  assert (s['eligible_clean_bytes'],s['eligible_clean_count'])==(131072,3)
  assert (s['evicted_bytes'],s['evicted_count'],s['omitted_bytes'],s['omitted_count'])==(98304,2,16941056,510)
  assert (s['dma_marked_count'],s['dma_marked_bytes'])==(2,131072)
  joins=[r for r in events if r['kind']==5];assert joins
  # Reproduce live allocation bytes independently: only CREATE/DESTROY change them.
  live={};peak=0
  for r in sorted(events,key=lambda r:r['seq']):
   if r['kind']==2:
    bid,gen,addr,size,usage,dedicated,res=struct.unpack('<IQQIHBB',r['payload']);live[(bid,gen)]=size
   elif r['kind']==3:
    bid,gen,cause,res,size=struct.unpack('<IQB3sI',r['payload']);assert live.pop((bid,gen))==size
   peak=max(peak,sum(live.values()))
  results[case]=dict(sample=s,age_sample_32=samples[-1],completed_submits=len(samples),peak_traced_buffer_bytes=peak,status=status)
 else:
  log=(d/'sdmc:/me1/t8-buffer-fatal.log').read_text()
  assert 'cause=vma_create' in log and 'size=131072' in log and 'ownership_published=0' in log
  reqline=next(x for x in log.splitlines() if x.startswith('T8_GC_REQUEST '))
  srcline=next(x for x in log.splitlines() if x.startswith('T8_GC_SOURCE '))
  def pairs(line):return {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
  req,source=pairs(reqline),pairs(srcline)
  assert req['origin']==2 and req['requested']==req['final_size']==131072 and req['sources']==1
  assert source['request']==req['request'] and source['size']==65536
  creates={}
  for r in events:
   if r['kind']==2:
    bid,gen,addr,size,_,_,_=struct.unpack('<IQQIHBB',r['payload']);creates[(bid,gen)]=(addr,size)
  key=(source['id'],source['generation']);assert creates[key]==(source['address'],source['size'])
  assert (req['final_address'],req['final_size']) not in creates.values(), 'no BUFFER_CREATE for failed replacement'
  assert not any(r['kind']==5 for r in events), 'no absorption on VMA failure'
  assert not any(r['kind']==3 and struct.unpack('<IQ',r['payload'][:12])==key for r in events)
  failed=[decode(r) for r in events if r['kind']==13 and decode(r)['generation']==0]
  if case=='abort':
   assert failed==[dict(request=req['request'],id=0,generation=0,result=-2)]
   assert status['dropped_queue']==0
  else:assert status['dropped_queue']>0
  runlog=(root/(case+'.log')).read_text();pending=re.search(r'INJECT_JOIN queued=(\d+) written=(\d+)',runlog)
  assert pending and int(pending[1])>0 and int(pending[2])==0
  results[case]=dict(request=req,source=source,queued_before_abort=int(pending[1]),status=status,journal_sha256=hashlib.sha256(log.encode()).hexdigest())
(root/'verify.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results,indent=2))
