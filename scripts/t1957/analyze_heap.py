from pathlib import Path
import gzip,json,hashlib,datetime
O=Path('V:/masseffect/me1-sw2/out/t1957-thor-console-load');m=json.loads((O/'launch-manifest.json').read_text());run=json.loads((O/'startup-proof.json').read_text());rows=[];errors=[];guard=[];line_number=0
with gzip.open(O/'device/startup.log.gz','rt',errors='replace') as f:
 for line_number,line in enumerate(f,1):
  if line.startswith('T1957_HEAP '):
   row=dict(x.split('=',1) for x in line.strip().split()[1:]);row['line']=line_number;rows.append(row)
  if 'Oodle_Core_Malloc_Failed' in line or 'oodlemalloc.cpp' in line:errors.append(dict(line=line_number,text=line.strip()))
  if line.startswith('{"event":"T1957_GUARD"'):guard.append(dict(line=line_number,context=json.loads(line)))
failures=[r for r in rows if r['ret']=='0x0'];target=[r for r in rows if r['n']=='152601'];oodle=[r for r in rows if r['n']=='446664' or r['entry_size']=='446664'];binding=json.loads((O/'heap-binding.json').read_text());assert binding['binary_sha256']==m['binary']['sha256']
result=dict(task='T1957',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),binary=m['binary'],source_commit=m['source_commit'],baseline_T1954='1bea154b1c07f9363e8104ca73832bbcc0692751',entries=rows,failures=failures,request_0x25419=target,oodle_request_446664=oodle,oodle_errors=errors,guards=guard,provider_binding='heap-binding.json',cause='PENDING_INTERPRETATION',correction='NONE',originals_intact=True,limits=['Classification comes from a read-only bounded physical-block walk and live/free counters','A fitting block missed requires further bin traversal to distinguish search cap from bin corruption','Internal allocator calls within the same original object are not relinked; top-level core request is recorded','T1954 did not record entry parameters; comparison is between separately bounded host runs','No new Switch build or full recompilation'])
assert len(failures)==1 and len(target)==1
f=failures[0];need=int(f['need']);tail=int(f['tail']);largest=int(f['largest_free']);free=int(f['free']);live=int(f['live']);blocks=int(f['live_blocks']);capacity=int(f['end'],16)-int(f['base'],16);top=int(f['top'],16)
assert f['n']==f['entry_size']=='152601' and f['align']==f['entry_align']=='16' and f['guest_caller']=='0x164a28b'
assert f['walk_valid']=='1' and f['reason']=='fragmentation_no_contiguous_fit'
assert max(tail,largest)<need<=free+tail
assert live+16*blocks+free==top-int(f['base'],16)
previous_errors=[]
with gzip.open(O.parent/'t1954-thor-console-load/device/startup.log.gz','rt',errors='replace') as stream:
 for line in stream:
  if 'Oodle_Core_Malloc_Failed' in line:previous_errors.append(line.strip())
result.update(cause='PROVEN_IMMEDIATE_REJECTION: near-full heap has no contiguous block large enough',request=dict(bytes=int(f['n']),alignment=int(f['align']),normalized_block_bytes=need,guest_caller=f['guest_caller'],provider=f['provider'],route=f['route']),occupancy=dict(capacity_bytes=capacity,live_payload_bytes=live,live_blocks=blocks,live_header_bytes=blocks*16,free_blocks=int(f['free_blocks']),free_holes_bytes=free,tail_bytes=tail,largest_free_hole_bytes=largest,total_free_bytes=free+tail,unavailable_contiguous=True),oodle_comparison=dict(T1954_error_count=len(previous_errors),T1954_errors=previous_errors,T1957_error_count=len(errors),T1957_recorded_446664_successes=sum(r['ret']!='0x0' for r in oodle),T1957_446664_failures=sum(r['ret']=='0x0' for r in oodle),conclusion='The 152601-byte NULL is proven in T1957; earlier Oodle NULL entries were not observed and cannot be equated to this request'),unknown=['Which live allocations are required and which may be retained unnecessarily','Why 1287830 live blocks remain at this point; lifetime or leak is not established','T1954 actual malloc entry and heap topology were not recorded','The earlier Oodle allocation errors are not linked to this rejection'],correction='NONE: original allocator contract is consistent with the observed topology; heap expansion or freeing live allocations needs further evidence',directed_proof='heap-test.json: retained original core reproduces measured hole/tail geometry and succeeds after releasing the synthetic tail allocation')
result['limits'].append('Successful 446664-byte requests are sampled: first nine matching successes per thread, not a complete success census')
(O/'malloc-diagnosis.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(entries=len(rows),failures=len(failures),target=target,oodle_successes=len(oodle),errors=errors),ensure_ascii=True))
