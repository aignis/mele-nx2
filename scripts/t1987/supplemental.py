"""Weak heap fallback and negative control of the unrelated-lock assertions."""
from pathlib import Path
import subprocess,fcntl,sys,re,resource
exec((Path(__file__).parent/'test.py').read_text().split("for mode in ['baseline','candidate']:")[0])
files=[root/'runtime/switch/source/lift_sync.c',root/'runtime/bare/libm_shims.c',tmp/'candidate-shim.c',here/'cache-fixture.c']
providers=[root/'runtime/switch/source'/('lift_'+n+'.c') for n in ['dispatch','heap','heap_core','equeue','videoout']]
wrap='-Wl,--wrap=pthread_mutex_lock,--wrap=pthread_cond_broadcast,--wrap=pthread_cond_wait'
# Weak heap: no resolve/op/fast heap definitions in the linked executable.
f=(here/'cache-fixture.c').read_text().replace('unsigned long long lift_tier2_counts[7];','int lift_heap_dispatch(const char*n,const uint64_t*a,uint64_t*r){return 0;}\nunsigned long long lift_tier2_counts[7];')
f=f.replace('ar[5]=rr;assert(lift_heap_dispatch("free",ar,&rr)&&rr==0);','ar[5]=rr;assert(hle_dispatch("free",ar)==0);')
f=f.replace('&&!lift_heap_resolve("malloc-extra")','')
(tmp/'weak-fixture.c').write_text(f)
weakfiles=[tmp/'weak-fixture.c' if p==here/'cache-fixture.c' else p for p in files]+[p for p in providers if p.name not in ['lift_heap.c','lift_heap_core.c']]
exe=tmp/'weak-heap';run('build-weak-heap',['aarch64-linux-gnu-gcc',*common,*incs,'-DTEST_CANDIDATE',*weakfiles,'-lm','-Wl,--gc-sections',wrap,'-o',exe])
with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX);run('qemu-weak-heap',['qemu-aarch64-static',exe])
# The production source is unchanged; only this isolated test unit is mutated.
s=(root/'runtime/switch/source/lift_dispatch.c').read_text();assert s.count('nc_route[h]=route;')==1
s=s.replace('nc_route[h]=route;','route.provider=lift_equeue_dispatch_op;nc_route[h]=route;');(tmp/'mutant-dispatch.c').write_text(s)
mutfiles=files+[tmp/'mutant-dispatch.c' if p.name=='lift_dispatch.c' else p for p in providers]
exe=tmp/'mutant';run('build-mutant',['aarch64-linux-gnu-gcc',*common,*incs,'-DTEST_CANDIDATE',*mutfiles,'-lm','-Wl,--gc-sections',wrap,'-o',exe])
with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX);p=subprocess.run(['qemu-aarch64-static',str(exe)],capture_output=True,text=True,timeout=60)
(out/'qemu-mutant.log').write_text(p.stdout+p.stderr);assert p.returncode==-6 and 'lock_calls==0' in p.stderr,(p.returncode,p.stderr)
print('PASS weak heap fallback; unrelated-provider mutant rejected by lock assertion')
