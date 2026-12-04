from pathlib import Path
import sys,json,hashlib,subprocess,re
out=Path(sys.argv[1]);r=json.loads((out/'receipt.json').read_text());g=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];checks=[]
for n in ['tests/t2993/run.py','tests/t2993/bank.cpp','tests/t2993/compose.py','runtime/cpp/atexit_registry.cpp','runtime/cpp/hle_reentry.cpp']:
 b=subprocess.check_output([*g,'show',r['commit']+':'+n]);h=hashlib.sha256(b).hexdigest();assert h==r['inputs'][n];checks.append(dict(path=n,sha256=h))
assert hashlib.sha256((out/'qemu.elf').read_bytes()).hexdigest()==r['binary_sha256']
parent=Path('/mnt/v/masseffect/me1-sw2/out/t2989-v3');allocator=[]
for n in ['runtime/switch/source/lift_heap.c','runtime/switch/source/lift_heap_core.c','runtime/switch/source/lift_heap_core.h','runtime/switch/source/lift_guest_arena.h','shim.c']:
 a=(out/'source'/n).read_bytes();assert a==(parent/'source'/n).read_bytes();allocator.append(dict(path=n,sha256=hashlib.sha256(a).hexdigest()))
traces=[]
for name in ['entry-16777219','entry-1000000000']:
 text=(out/(name+'.log')).read_text();old=(parent/(name+'.log')).read_text();lines=text.splitlines()
 for tag in ['CTOR_ENTER ','CTOR_RETURN ','CXA_REGISTER ','STARTUP_REGISTER ','WCSLEN_INPUT ','WCSLEN_RESULT ','WCSLEN_RESUME ']:
  assert [l for l in lines if l.startswith(tag)]==[l for l in old.splitlines() if l.startswith(tag)],tag
 req=next(l for l in lines if l.startswith('MALLOC_REQUEST'));assert 'size=8 resume=6bbb89' in req
 result=next(l for l in lines if l.startswith('MALLOC_RESULT'));ptr=int(re.search(r'pointer=([0-9a-f]+)',result)[1],16);assert ptr>=0x10001000
 resume=next(l for l in lines if l.startswith('MALLOC_RESUME'));assert f'rax={ptr:x}' in resume and 'pc=6bbb89' in resume
 use=next(l for l in lines if l.startswith('MALLOC_FIRST_USE'));assert f'address={ptr:x} value=23dadc8' in use
 publish=next(l for l in lines if l.startswith('MALLOC_PUBLISH'));assert f'pointer={ptr:x}' in publish
 boundary=next(l for l in lines if l.startswith('T2993_BOUNDARY'));assert 'reason=malloc first use verified pc=6bbb9d entered=21 returned=20' in boundary and 'pending=19 callbacks=0' in boundary
 assert text.count('LIFT_HEAP_INIT ')==1
 traces.append(dict(name=name,request=req,result=result,resume=resume,first_use=use,publish=publish,boundary=boundary,heap_init=next(l for l in lines if l.startswith('LIFT_HEAP_INIT '))))
e=dict(task='T2993',status='PASS',compiled_commit=r['commit'],binary_sha256=r['binary_sha256'],source_checks=checks,allocator_identical_to_T2989=allocator,traces=traces,limits=['Same live context and heap from ELF entry 0x80; no reset, injected pointer or heap substitute. Existing allocator lazy initialization retained.','20 constructors returned; constructor21 continues only through first malloc store and publication, no complete boot or timing claim.','Inherited guard fixture, deferred scheduler and F4 parity limited to prior first-constructor slice.'])
(out/'evidence.json').write_text(json.dumps(e,indent=2)+'\n');print(json.dumps(e))
