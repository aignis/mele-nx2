"""Validate real getter/text/sink and recovered fatal correlation, including losses."""
from pathlib import Path
import collections,hashlib,json,re,statistics,struct,sys
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'tools'))
from read_gc_trace import iter_trace
from decode_gc_submit import decode
p=Path(sys.argv[1]).resolve()
def kv(text):return dict(re.findall(r'([a-zA-Z_0-9]+)=([^ \n]+)',text))
def records(mode):return list(iter_trace(p/mode/'trace.bin'))
normal=records('normal');header=normal[0];status=[x['status'] for x in normal if 'status' in x][-1]
assert status['final']==1 and status['queued']==0 and status['written']==status['accepted']==status['attempted']
assert sum(status[k] for k in status if k.startswith('dropped_'))==0
text=(p/'normal/t8-telemetry.log').read_text();lines=[l for l in text.splitlines() if 'GC_SUBMIT' in l]
assert all('build='+header['build'] in l and 'run='+header['run'] in l and ' tick=' in l for l in lines)
parsed=[kv(l) for l in lines];fresh=[x for x in parsed if x.get('fresh')=='1'];assert [int(x['submit']) for x in fresh]==list(range(33))
assert len([x for x in parsed if x['state']=='absent'])==1 and len([x for x in parsed if x['state']=='busy'])==1
repeats=[x for x in parsed if x.get('fresh')=='0'];assert repeats and all('evicted_logical_bytes' not in x and 'age_bytes_0' not in x for x in repeats)
assert fresh[0]['eligible_clean_bytes']=='131072' and fresh[0]['evicted_logical_bytes']=='98304'
assert all(x['evicted_logical_bytes']=='0' and x['dma_first_mark_bytes']=='0' for x in fresh[1:])
assert all(x['age_submit']=='0' for x in fresh[:32]);assert fresh[32]['age_submit']=='32' and fresh[32]['age_bytes_1']=='19333120'
assert 'RUN_END' in text and max(int(x['tick']) for x in fresh)>5000
samples=[decode(x) for x in normal if x.get('kind')==14];assert [x['submit'] for x in samples]==list(range(33))
heaps=[decode(x) for x in normal if x.get('kind')==15];assert [x['gpu_submit_id'] for x in heaps]==[0,16,32]
for x in heaps:
 assert x['tick_ns']>0 and x['heap_count']>0
 assert sum(h['vk_device_memory_count'] for h in x['heaps'])==x['vk_device_memory_count_vma_owned']
 assert sum(h['vma_allocation_count'] for h in x['heaps'])==x['vma_allocation_count']
 assert all(h['largest_unused_range_bytes']<=h['block_bytes'] for h in x['heaps'])
fatal=records('abort-full');fatal_status=[x['status'] for x in fatal if 'status' in x][-1];assert fatal_status['final']==1 and fatal_status['queued']==0
assert fatal_status['accepted']==fatal_status['written']==256 and fatal_status['dropped_queue']>0
assert fatal_status['attempted']==fatal_status['accepted']+sum(v for k,v in fatal_status.items() if k.startswith('dropped_'))
d=p/'abort-full';journal=(d/'sdmc:/me1/t8-buffer-fatal.log').read_text();jlines=journal.splitlines();minimum=kv(jlines[0]);request=kv(jlines[1]);sources=[kv(l) for l in jlines if l.startswith('T8_GC_SOURCE')]
assert minimum['build']==header['build'] and minimum['run']==header['run'] and minimum['cause']=='vma_create' and minimum['vk_result']=='-2'
assert minimum['ownership_published']=='0' and request['origin']=='2' and int(request['sources'])==len(sources)==1
json_path=next((d/'sdmc:/me1').glob('*-oom.json'));document=json.loads(json_path.read_text());m=document['ME1Telemetry']
assert m['build']==minimum['build'] and m['run']==minimum['run'] and m['request_id']==int(request['request'])
assert m['request_submit']==int(request['submit']) and m['requested_bytes']==int(request['final_size'])==131072
assert m['request_original_bytes']==int(request['requested']) and m['request_sources']==len(sources)
assert m['request_source_live_bytes']==sum(int(x['size']) for x in sources)==65536
creates={}
for x in fatal:
 if x.get('kind')==2:
  ident,gen,address,size,usage,dedicated,reserved=struct.unpack('<IQQIHBB',x['payload']);creates[(ident,gen)]=(address,size)
for ordinal,source in enumerate(sources):
 assert source['request']==request['request'] and int(source['ordinal'])==ordinal
 assert creates[(int(source['id']),int(source['generation']))]==(int(source['address']),int(source['size']))
assert not any(x.get('kind') in [3,5] for x in fatal) # none released/absorbed on failure
results=[decode(x) for x in fatal if x.get('kind')==13];assert not any(x['request']==m['request_id'] for x in results) # failure result itself was lost, accounted
log=(p/'abort-full.log').read_text();sync=re.search(r'E2_FATAL_SYNC minimum=(\d+) json=(\d+) trace=(\d+)',log);assert sync and all(int(x)>0 for x in sync.groups())
assert 'INJECT_JOIN queued=256 written=0' in log
cost=[int(x) for x in re.findall(r'E2_SAMPLE_COST[^\n]*total_ns=(\d+)',(p/'normal.log').read_text())]
read_cost=[int(x['read_ns']) for x in parsed]
summary={'series':{'fresh_submits':len(fresh),'first_submit':0,'last_submit':32,'absent':1,'busy':1,'repeated':len(repeats),'text_bytes':len(text.encode()),'gc_records':len(samples),'vma_heap_records':len(heaps),'vma_backend_submits':[0,16,32],'status':status,'snapshot_read_ns_min':min(read_cost),'snapshot_read_ns_max':max(read_cost),'sample_cost_count':len(cost),'sample_cost_ns_median':statistics.median(cost) if cost else None,'sample_cost_ns_max':max(cost) if cost else None},'fatal':{'request_id':m['request_id'],'request_bytes':m['requested_bytes'],'source_live_bytes':m['request_source_live_bytes'],'sources':sources,'json_bytes':json_path.stat().st_size,'json_sha256':hashlib.sha256(json_path.read_bytes()).hexdigest(),'status':fatal_status,'sync_counts':list(map(int,sync.groups()))},'scope':'real VMA + lavapipe; accelerated sampler ticks; profile/affinity host adapters; no NRO or NVK validation'}
(p/'verify.json').write_text(json.dumps(summary,indent=2)+'\n');print('E2_SERIES_POST_START_AND_SATURATED_FATAL_CORRELATION_PASS')
