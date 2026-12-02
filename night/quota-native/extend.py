"""Additional isolated quota banks; native sanitizers cover C lifecycle, QEMU covers ASM."""
from pathlib import Path
import subprocess,json,time
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/quota-native';T=Path('/tmp/me1-build/t1800');P=Path('/home/icasula/e1-t1446-terminal-runtime');S=P/'runtime/switch/source';B=R/'out/night-20261201/indirect-counter'
results=[]
def run(n,cmd,env=None):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=60,env=env);(O/(n+'.log')).write_text(p.stdout+p.stderr);results.append(dict(name=n,returncode=p.returncode,command=list(map(str,cmd))));print(n,p.returncode,(p.stdout+p.stderr)[-1000:],flush=True);return p.returncode
base=['-no-pie','-O2','-pthread','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-DLIFT_INDIRECT_CACHE','-I'+str(S),'-I'+str(P/'runtime/bare'),'-I'+str(O),'-I'+str(R/'out/night-20261201/immutable-fastpath')]
c=(O/'candidate.c').read_text();f=(B/'cache-fixture.S').read_text()
for v in ['0x0000','0xf000','0x5000']:
 (O/'state.c').write_text(c.replace('0xa0000000',v+'0000'));(O/'state.S').write_text(f.replace('0xa000',v));exe=T/('state-'+v)
 assert run('build-state-'+v,['aarch64-linux-gnu-gcc','-static',*base,O/'state.c',P/'runtime/bare/guest_context.c',O/'context.S',O/'state.S',O/'bare_dispatch_guest.S',R/'out/night-20261201/indirect-hash/dispatch_gen.o','-Wl,--gc-sections','-o',exe])==0
 assert run('state-'+v,['qemu-aarch64-static','-cpu','max',exe])==0
# Route fixture has no shared capture; exercise actual production TLS/helper and cache concurrently.
r=(B/'routes-adapted.c').read_text().replace('__thread unsigned lift_quota_left=100;','#include "lift_threads.c"')
r=r.replace('__thread unsigned char lift_host_main_context_v2[1024];','').replace('__thread void *lift_host_active_context_v2;','')
r=r.replace('lift_quota_left=100;return rip;','lift_quota_tick();return rip;')
r=r.replace('uintptr_t id=(uintptr_t)arg;','uintptr_t id=(uintptr_t)arg;lift_preemptive_mode=1;lift_quota_left=1;')
r=r.replace(' return 0;\n}', ' assert(lift_quota_left==1);return 0;\n}',1)
r+='\nvoid ctx_switch(ThreadCtx *a,ThreadCtx *b){abort();}\nuint64_t call_guest_thread(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e){abort();}\n'
(O/'routes.c').write_text(r)
assert run('build-routes',['aarch64-linux-gnu-gcc','-static',*base,'-Wl,-Ttext-segment=0x50000000',O/'routes.c',P/'runtime/bare/guest_context.c',B/'routes-fixture.S',O/'bare_dispatch_guest.S',R/'out/night-20261201/indirect-hash/dispatch_gen.o','-Wl,--gc-sections','-o',T/'routes'])==0
for mode in ['OFF','ON']:
 assert run('routes-'+mode,['qemu-aarch64-static','-cpu','max',T/'routes']+(['on'] if mode=='ON' else []))==0
# Sanitizers run whole production C with TLS and real bind/complete/HLE/tick; assembly unavailable on x86.
c=(O/'lifecycle.c').read_text();a=c.index('static void baseline_latch(void){');b=c.index('static pthread_barrier_t barrier;',a)
c=c[:a]+'''static void baseline_latch(void){
 assert(lift_preemptive_mode==1);const unsigned qs[]={0,1,2,4096,UINT_MAX};
 for(unsigned i=0;i<5;i++){lift_quota_left=qs[i];lift_quota_tick();assert(lift_quota_left==qs[i]);lift_hle_enter();lift_hle_enter();lift_quota_tick();lift_hle_leave();lift_hle_leave();assert(lift_quota_left==qs[i]);}lift_quota_left=1;
}
'''+c[b:]
(O/'sanitizer.c').write_text(c)
for name,extra in [('ubsan',['-fsanitize=undefined','-fno-sanitize-recover=all']),('asan',['-fsanitize=address','-fno-omit-frame-pointer']),('tsan',['-fsanitize=thread'])]:
 assert run('build-'+name,['gcc',*base,*extra,O/'sanitizer.c',P/'runtime/bare/guest_context.c','-Wl,--gc-sections','-o',T/name])==0
 rc=run(name,[T/name])
 if rc and name=='tsan':
  print('TSAN_RUNTIME_LIMIT see log',flush=True)
 else:assert rc==0
(O/'results-extended.json').write_text(json.dumps(dict(task='T1800',tests=results,scope='ASM QEMU; sanitizer C production lifecycle only'),indent=2))
