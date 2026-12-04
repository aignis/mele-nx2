from pathlib import Path
import sys,json,hashlib,subprocess,re,struct,zipfile
out=Path(sys.argv[1]);r=json.loads((out/'receipt.json').read_text());g=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];checks=[]
for n in ['tests/t3009/run.py','tests/t3009/bank.cpp','tests/t3009/compose.py','runtime/cpp/atexit_registry.cpp','runtime/cpp/hle_reentry.cpp']:
 b=subprocess.check_output([*g,'show',r['commit']+':'+n]);h=hashlib.sha256(b).hexdigest();assert h==r['inputs'][n];checks.append(dict(path=n,sha256=h))
assert hashlib.sha256((out/'qemu.elf').read_bytes()).hexdigest()==r['binary_sha256']
parent=Path('/mnt/v/masseffect/me1-sw2/out/t2993-v1');allocator=[]
for n in ['runtime/switch/source/lift_heap.c','runtime/switch/source/lift_heap_core.c','runtime/switch/source/lift_heap_core.h','shim.c']:
 b=(out/'source'/n).read_bytes();assert b==(parent/'source'/n).read_bytes();allocator.append(dict(path=n,sha256=hashlib.sha256(b).hexdigest()))
composition=json.loads((out/'composition.json').read_text())
for row in composition['compositions']:
 assert hashlib.sha256((Path('/mnt/v/masseffect/me1-sw2/out/t2873/generated')/row['chunk']).read_bytes()).hexdigest()==row['chunk_sha256']
assert hashlib.sha256((out/'source/tree.cpp').read_bytes()).hexdigest()==r['inputs']['tree.cpp']
reloc=dict(struct.iter_unpack('<QQ',(out/'relocations.bin').read_bytes()));traces=[]
def fields(l):return dict(re.findall(r'(\w+)=([^ ]+)',l))
for name in ['entry-16777219','entry-1000000000']:
 lines=(out/(name+'.log')).read_text().splitlines();enters=[];returns=[];pending=0;allocations=[];results=[]
 for l in lines:
  if l.startswith('STARTUP_REGISTER '):pending+=1;assert int(fields(l)['pending'])==pending
  if l.startswith('CXA_REGISTER '):pending+=1;assert int(fields(l)['pending'])==pending
  if l.startswith('CTOR_ENTER '):
   f=fields(l);i=len(enters)+1;assert int(f['ordinal'])==i and int(f['pending'])==pending;assert int(f['slot'],16)==0x2645538-8*(i-1) and reloc[int(f['slot'],16)]==int(f['target'],16);assert int(f['caller_rsp'],16)==0x2faffb8;enters.append(f)
  if l.startswith('CTOR_RETURN '):
   f=fields(l);i=len(returns)+1;entry=enters[i-1];assert int(f['ordinal'])==i and f['pc']=='74' and f['rsp']=='2faffb8' and f['slot']==entry['slot'] and f['target']==entry['target'];assert int(f['pending'])==pending and int(f['new_callbacks'])==pending-int(entry['pending']);returns.append(f)
  if l.startswith('MALLOC_REQUEST '):
   f=fields(l);assert int(f['ordinal'])==len(allocations)+1;allocations.append(f)
  if l.startswith('MALLOC_RESULT '):
   f=fields(l);assert int(f['ordinal'])==len(results)+1;ptr=int(f['pointer'],16);top=int(f['heap_top'],16);request=allocations[-1];assert ptr and int(f['usable'])>=int(request['size']) and ptr+int(request['size'])<=top;assert f['heap_reset']=='0';results.append(f)
 assert len(returns)>=20 and len(enters)>=21 and len(allocations)==len(results)>=1
 assert allocations[0]['size']=='8' and allocations[0]['resume']=='6bbb89' and results[0]['pointer']=='10001010'
 assert sum(l.startswith('LIFT_HEAP_INIT ') for l in lines)==1
 boundary=next(l for l in lines if l.startswith('T3009_BOUNDARY'));bf=fields(boundary);assert int(bf['entered'])==len(enters) and int(bf['returned'])==len(returns) and int(bf['pending'])==pending
 free_requests=[l for l in lines if l.startswith('FREE_REQUEST ')];free_results=[l for l in lines if l.startswith('FREE_RESULT ')];free_returns=[l for l in lines if l.startswith('FREE_RETURN ')];assert len(free_requests)==len(free_results)==len(free_returns)>0
 live={};last_realloc=None
 for l in lines:
  f=fields(l)
  if l.startswith('MALLOC_RESULT '):
   p=int(f['pointer'],16);assert p not in live;live[p]=(1,int(f['ordinal']),int(f['usable']))
  if l.startswith('REALLOC_REQUEST '):last_realloc=f
  if l.startswith('REALLOC_RESULT '):
   p=int(last_realloc['pointer'],16)
   if p:assert p in live and live.pop(p)[2]==int(last_realloc['old_usable'])
   p=int(f['pointer'],16);assert p not in live;live[p]=(2,int(f['ordinal']),int(f['usable']))
  if l.startswith('FREE_REQUEST '):
   p=int(f['pointer'],16)
   if p:assert live[p]==(int(f['origin_kind']),int(f['origin_ordinal']),int(f['usable']))
  if l.startswith('FREE_RESULT '):
   p=int(f['pointer'],16)
   if p:assert p in live;del live[p]
 for i,(req,res,ret) in enumerate(zip(free_requests,free_results,free_returns),1):
  a,b,c=fields(req),fields(res),fields(ret);assert int(a['ordinal'])==i and a['ordinal']==b['ordinal']==c['ordinal'];assert b['usable_after']=='0' and b['return']=='0' and b['released']=='1' and b['heap_reset']=='0';assert c['rax']=='0' and c['pc']==a['resume'] and int(c['rsp'],16)==int(a['rsp'],16)+8
 first_free=fields(free_requests[0]);assert first_free['pointer']=='12004eb0' and first_free['usable']=='64' and first_free['origin_kind']=='1' and first_free['origin_ordinal']=='14' and first_free['resume']=='164a2c7'
 realloc_requests=[l for l in lines if l.startswith('REALLOC_REQUEST ')];realloc_results=[l for l in lines if l.startswith('REALLOC_RESULT ')];realloc_returns=[l for l in lines if l.startswith('REALLOC_RETURN ')]
 assert len(realloc_requests)==len(realloc_results)==len(realloc_returns)>0
 for i,(req,res,ret) in enumerate(zip(realloc_requests,realloc_results,realloc_returns),1):
  a,b,c=fields(req),fields(res),fields(ret);assert int(a['ordinal'])==i and b['ordinal']==c['ordinal']==a['ordinal'];assert len(bytes.fromhex(a['bytes']))==min(int(a['preserved']),256);assert b['bytes']==a['bytes'] and int(b['preserved'])==min(int(a['old_usable']),int(a['size'])) and b['content_equal']=='1' and b['heap_reset']=='0';assert int(b['usable'])>=int(a['size']);assert c['pc']==a['resume'] and c['rax']==b['pointer'] and int(c['rsp'],16)==int(a['rsp'],16)+8
 first=fields(realloc_requests[0]);assert first['pointer']=='120010d0' and first['size']=='192' and first['old_usable']=='64' and first['resume']=='62e82b';raw=bytes.fromhex(first['bytes']);assert len(raw)==64 and any(raw)
 case_args=[l for l in lines if l.startswith('STRCASECMP_ARG ')];case_results=[l for l in lines if l.startswith('STRCASECMP_RESULT ')];case_returns=[l for l in lines if l.startswith('STRCASECMP_RETURN ')]
 assert len(case_args)==2*len(case_results) and len(case_results)==len(case_returns)>0
 for i,(result,ret) in enumerate(zip(case_results,case_returns),1):
  a,b=fields(result),fields(ret);assert int(a['ordinal'])==i and b['ordinal']==a['ordinal'] and b['pc']==a['resume'] and b['rax']==a['raw'] and int(b['rsp'],16)==int(a['rsp'],16)+8
  for j in range(2):
   f=fields(case_args[2*(i-1)+j]);raw=bytes.fromhex(f['bytes']);assert raw[-1]==0 and len(raw)==int(f['length'])+1
  x,y=[bytes.fromhex(fields(case_args[2*(i-1)+j])['bytes']).lower() for j in range(2)];expected=next((a-b for a,b in zip(x,y) if a!=b),0);assert int(a['signed'])==expected
 assert fields(case_args[0])['address']=='258c5b6' and fields(case_args[1])['address']=='2faf958' and fields(case_returns[0])['pc']=='6bc34e'
 guards=[l for l in lines if l.startswith('GUARD_PASS ')]
 simd=[l for l in lines if l.startswith('BOUNDARY_XMM ')];assert simd
 rows=[l for l in lines if l.startswith('BOUNDARY_PENDING')];assert len(rows)==pending
 traces.append(dict(name=name,boundary=boundary,cpu=next(l for l in lines if l.startswith('CPU ')),constructors_entered=enters,constructors_returned=returns,allocations=allocations,allocation_results=results,pending=rows,heap=next(l for l in lines if l.startswith('HEAP_BOUNDARY ')),simd=simd,free_requests=free_requests,free_results=free_results,free_returns=free_returns,guards=guards,realloc_requests=realloc_requests,realloc_results=realloc_results,realloc_returns=realloc_returns,strcasecmp_args=case_args,strcasecmp_results=case_results,strcasecmp_returns=case_returns,unresolved=[l for l in lines if l.startswith(('UNRESOLVED_IMPORT','UNACCREDITED_PROVIDER'))]))
for t in traces:
 assert int(t['constructors_returned'][1]['rax'],16)==int(t['name'].split('-')[1])
for key in ['boundary','cpu','constructors_entered','allocations','allocation_results','pending','heap','unresolved','strcasecmp_args','strcasecmp_results','strcasecmp_returns','realloc_requests','realloc_results','realloc_returns','guards','free_requests','free_results','free_returns']:assert traces[0][key]==traces[1][key],key
for i,(a,b) in enumerate(zip(traces[0]['constructors_returned'],traces[1]['constructors_returned'])):
 assert {k:v for k,v in a.items() if not(i==1 and k=='rax')}=={k:v for k,v in b.items() if not(i==1 and k=='rax')}

with zipfile.ZipFile(out/'traces.zip','w',zipfile.ZIP_DEFLATED) as z:
 for n in ['entry-16777219.log','entry-1000000000.log','cpp.log','f4.log','tail.log']:z.write(out/n,n)
e=dict(task='T3009',status='PASS',compiled_commit=r['commit'],artifact_root=str(out),binary_sha256=r['binary_sha256'],source_checks=checks,allocator_identical_to_T2993=allocator,composition=composition,traces=traces,trace_archive_sha256=hashlib.sha256((out/'traces.zip').read_bytes()).hexdigest(),limits=['Inherited guard fixture and deferred scheduler; no complete boot or Switch validation. F4 parity only prior first-constructor slice.','No invented semantics or native fallback; existing generated CFG cases composed on demand; first unresolved dependency stops explicitly.'])
(out/'evidence.json').write_text(json.dumps(e,indent=2)+'\n');print(json.dumps(dict(status=e['status'],runs=[dict(name=t['name'],boundary=t['boundary'],allocations=len(t['allocations'])) for t in traces])))
