"""Compile gates/stats OFF/ON and software flags retained on native fast hits."""
from pathlib import Path
import subprocess,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/quota-native';T=Path('/tmp/me1-build/t1800');P=Path('/home/icasula/e1-t1446-terminal-runtime');S=P/'runtime/switch/source';B=R/'out/night-20261201/indirect-counter'
results=[]
def run(n,cmd):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=60);(O/(n+'.log')).write_text(p.stdout+p.stderr);results.append(dict(name=n,returncode=p.returncode,command=list(map(str,cmd))));print(n,p.returncode,(p.stdout+p.stderr)[-300:],flush=True);assert p.returncode==0
base=['-static','-no-pie','-O2','-pthread','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-DLIFT_INDIRECT_CACHE','-I'+str(S),'-I'+str(P/'runtime/bare'),'-I'+str(O),'-I'+str(R/'out/night-20261201/immutable-fastpath')]
c=(O/'candidate.c').read_text()
a=c.index('static void baseline_latch(void){');b=c.index('static pthread_barrier_t barrier;',a)
body=r'''static void baseline_latch(void){
 pthread_mutex_lock(&fixture_lock);const unsigned qs[]={0,1,2,4096,UINT_MAX};
 for(unsigned i=0;i<5;i++){lift_quota_left=qs[i];unsigned d=diag_calls;
 cache_call(0x20);inspect_slow();cache_jump(0x20);inspect_slow();
 lift_hle_enter();cache_jump(0x20);lift_hle_leave();
 assert(diag_calls==d+3 && lift_quota_left==qs[i]);}
 pthread_mutex_unlock(&fixture_lock);
}
'''
for mode in ['LIFT_SHEPARD_TRACE','LIFT_INDIRECT_DIAGNOSTIC']:
 (O/'gates.c').write_text(c[:a]+body+c[b:]);exe=T/mode
 run('build-'+mode,['aarch64-linux-gnu-gcc',*base,'-D'+mode,O/'gates.c',P/'runtime/bare/guest_context.c',O/'context.S',B/'cache-fixture.S',O/'bare_dispatch_guest.S',R/'out/night-20261201/indirect-hash/dispatch_gen.o','-Wl,--gc-sections','-o',exe]);run(mode,['qemu-aarch64-static','-cpu','max',exe])
c=c.replace('unsigned d=diag_calls;\n  for','unsigned d=diag_calls;uint64_t saved[128];memcpy(saved,test_context,sizeof saved);\n  for')
c=c.replace('assert(lift_quota_left==values[i] && diag_calls==d);','assert(lift_quota_left==values[i] && diag_calls==d && !memcmp(saved,test_context,sizeof saved));')
(O/'software-flags.c').write_text(c)
run('build-software-flags',['aarch64-linux-gnu-gcc',*base,O/'software-flags.c',P/'runtime/bare/guest_context.c',O/'context.S',B/'cache-fixture.S',O/'bare_dispatch_guest.S',R/'out/night-20261201/indirect-hash/dispatch_gen.o','-Wl,--gc-sections','-o',T/'flags']);run('software-flags',['qemu-aarch64-static','-cpu','max',T/'flags'])
(O/'results-gates.json').write_text(json.dumps(dict(task='T1800',tests=results),indent=2))
