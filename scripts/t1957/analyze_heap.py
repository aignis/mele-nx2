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
(O/'malloc-diagnosis.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(entries=len(rows),failures=len(failures),target=target,oodle=oodle,errors=errors),ensure_ascii=True))
