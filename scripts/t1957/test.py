from pathlib import Path
import subprocess,json,hashlib,sys
W=Path('/mnt/v/masseffect/wt-e1-native-compose');O=Path('/mnt/v/masseffect/me1-sw2/out/t1957-thor-console-load');T=Path('/tmp/me1-build/t1957');O.mkdir(exist_ok=True);T.mkdir(parents=True,exist_ok=True)
C=sys.argv[1];checks=[]
if '--heap-only' not in sys.argv:
 for n in ['test.c','witness.h','decode.h']:
  p=W/'scripts/t1957'/n;b=subprocess.check_output(['git','-C','/mnt/v/masseffect/me1-sw2','show',C+':scripts/t1957/'+n]);assert b==p.read_bytes();checks.append(dict(path='scripts/t1957/'+n,sha256=hashlib.sha256(b).hexdigest()))
 (T/'trap-guard.jsonl').write_text('')
 cmd=['aarch64-linux-gnu-gcc','-static','-O1','-g',str(W/'scripts/t1957/test.c'),'-o',str(T/'test')];subprocess.run(cmd,check=True)
 p=subprocess.run(['qemu-aarch64-static',str(T/'test')],cwd=T,capture_output=True,text=True,timeout=30);(O/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
 records=[json.loads(x) for x in (T/'world-witness.jsonl').read_text().splitlines()];w=next(x for x in records if x['root_matches_MapNOR01']);assert w['root_matches_MapNOR01'] and w['nodes'][-1]['name']=='MapNOR01';assert any(x['eax']==1 and x['nodes'][-1]['name']=='entrymenu' and not x['root_matches_MapNOR01'] for x in records)
 guards=[json.loads(x) for x in (T/'trap-guard.jsonl').read_text().splitlines()];assert [g['reason'] for g in guards]==['unexpected_pc','return_guest_base_mismatch','application_guest_base_mismatch','unsupported_displaced_opcode'];assert all(len(g['registers'])==31 for g in guards)
 (O/'qemu-guards.json').write_text(json.dumps(guards,indent=2)+'\n')
 (O/'test.json').write_text(json.dumps(dict(status='PASS_QEMU',commit=C,command=cmd,sources=checks,log_sha256=hashlib.sha256((O/'qemu.log').read_bytes()).hexdigest(),witness=w),indent=2)+'\n');print('PASS_QEMU')
 
# Test observer against exact retained core object, never a recompiled substitute.
import importlib.util
for n in ['heap_probe.c','heap_test.c','heap_mocks.c','heap_abi.h']:
 p=W/'scripts/t1957'/n;b=subprocess.check_output(['git','-C','/mnt/v/masseffect/me1-sw2','show',C+':scripts/t1957/'+n]);assert b==p.read_bytes()
core=Path('/mnt/v/masseffect/me1-sw2/out/t1931-thor133/objects/lift_heap_core.o');assert hashlib.sha256(core.read_bytes()).hexdigest()=='db44ef89e45f9a58d7fcf8f785dce3683ed0962cc576fc435017561de92ca5bf'
wraps=['lift_heap_malloc','lift_heap_calloc','lift_heap_realloc','lift_heap_memalign','lift_heap_dispatch','lift_fast_heap_malloc','lift_fast_heap_calloc','lift_fast_heap_realloc']
cmd=['aarch64-linux-gnu-gcc','-static','-O1','-g','-ffixed-x26','-ffixed-x28',str(W/'scripts/t1957/heap_probe.c'),str(W/'scripts/t1957/heap_test.c'),str(W/'scripts/t1957/heap_mocks.c'),str(core),'-o',str(T/'heap_test')]+['-Wl,--wrap='+x for x in wraps]
subprocess.run(cmd,check=True);p=subprocess.run(['qemu-aarch64-static',str(T/'heap_test')],cwd=T,capture_output=True,text=True,timeout=30);(O/'heap-qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
for reason in ['request_exceeds_capacity','fragmentation_no_contiguous_fit','insufficient_total_free','fitting_free_block_missed']:assert 'reason='+reason in p.stdout,reason
assert 'entry_size=152601' in p.stdout and 'guest_caller=0x164a28b' in p.stdout
(O/'heap-test.json').write_text(json.dumps(dict(status='PASS_QEMU',commit=C,command=cmd,retained_core_sha256=hashlib.sha256(core.read_bytes()).hexdigest(),log_sha256=hashlib.sha256((O/'heap-qemu.log').read_bytes()).hexdigest(),coverage=['real retained core','four rejection categories','real dispatch entry size and caller','wrapper preserves return and allocator bytes']),indent=2)+'\n');print('PASS_HEAP_QEMU')
