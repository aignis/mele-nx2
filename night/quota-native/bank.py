"""Extend first gate with native limits, actual cooperative helper guards and gates."""
from pathlib import Path
import subprocess,json,time,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/quota-native';T=Path('/tmp/me1-build/t1800');P=Path('/home/icasula/e1-t1446-terminal-runtime');S=P/'runtime/switch/source';B=R/'out/night-20261201/indirect-counter'
code=(O/'lifecycle.c').read_text()
a=code.index('static void baseline_latch(void){');b=code.index('static pthread_barrier_t barrier;',a)
body=r'''
extern unsigned long recomp_lookup_calls;
extern void _fn_0x20(void);
static void inspect(void){
 assert(captured.x[0]==0x20);
 for(unsigned i=1;i<30;i++)if(i!=16)assert(captured.x[i]==i*101u);
 assert(captured.x[16]==(uintptr_t)_fn_0x20 && captured.x[30]==expected_lr);
 assert(captured.nzcv==0xa0000000 && captured.fpcr==0x400000 && captured.fpsr==0x10);
 for(unsigned q=0;q<32;q++)for(unsigned b=0;b<16;b++)assert(captured.q[q][b]==q+1);
}
static void inspect_slow(void){
 for(unsigned i=8;i<30;i++)if(i!=16 && i!=17)assert(captured.x[i]==i*101u);
 assert(captured.nzcv==0xa0000000 && captured.fpcr==0x400000 && captured.fpsr==0x10);
 for(unsigned q=0;q<32;q++)for(unsigned b=0;b<16;b++)assert(captured.q[q][b]==q+1);
}
static void baseline_latch(void){
 pthread_mutex_lock(&fixture_lock);
 assert(lift_preemptive_mode==1);
 const unsigned values[]={0,1,2,4096,UINT_MAX};
 lift_quota_left=2;cache_call(0x20); /* populate */
 for(unsigned i=0;i<5;i++){
  lift_quota_left=values[i];lift_quota_tick();assert(lift_quota_left==values[i]);
  unsigned d=diag_calls;
  for(unsigned j=0;j<16;j++){cache_call(0x20);inspect();cache_jump(0x20);inspect();}
  assert(lift_quota_left==values[i] && diag_calls==d);
  lift_hle_enter();lift_hle_enter();cache_jump(0x20);inspect();lift_hle_leave();lift_hle_leave();
  assert(lift_quota_left==values[i] && diag_calls==d);
  lift_fast_diag_block=1;cache_call(0x20);inspect_slow();lift_fast_diag_block=0;
  assert(diag_calls==d+1 && lift_quota_left==values[i]);
  recomp_sample_enabled=1;cache_jump(0x20);inspect_slow();recomp_sample_enabled=0;
  assert(diag_calls==d+2 && lift_quota_left==values[i]);
 }
 pthread_mutex_unlock(&fixture_lock);
}
'''
code=code[:a]+body+code[b:]
code=code.replace('assert(lift_quota_left==1);','assert(lift_quota_left==UINT_MAX);').replace('lift_quota_left==1);\n puts','lift_quota_left==UINT_MAX);\n puts')
code=code.replace('PRODUCTION_LIFECYCLE_BASELINE_LATCH_PASS','NATIVE_LIMITS_ABI_GATES_LIFECYCLE_PASS')
code=code.replace(' puts("NATIVE_LIMITS',r'''
 /* Actual cooperative helper; scheduler entry is trapped, so guards must prevent yield. */
 lift_preemptive_mode=0;g_started=0;lift_yield_quota=4096;
 for(unsigned q=0;q<3;q++){lift_quota_left=q;cache_call(0x20);assert(lift_quota_left==(q>1?q-1:4096));}
 g_started=1;lift_quota_left=0;lift_hle_enter();unsigned long long skipped=lift_quota_skipped_hle;
 cache_jump(0x20);assert(lift_quota_left==4096 && lift_quota_skipped_hle==skipped+1);lift_hle_leave();
 /* All worker slots DONE: no other runnable context. */
 lift_quota_left=1;cache_call(0x20);assert(lift_quota_left==4096);
 lift_yield_quota=0;lift_quota_left=0;cache_jump(0x20);assert(lift_quota_left==UINT_MAX);
 puts("COOPERATIVE_REAL_HELPER_GUARDS_PASS no-start/HLE/no-runnable/disabled");
 puts("NATIVE_LIMITS''')

code=code.replace('void ctx_switch(ThreadCtx *a,ThreadCtx *b){(void)a;(void)b;abort();}','')
code=code.replace('int main(void){','static volatile int cooperative_ran;\nstatic void cooperative_peer(void){cooperative_ran=1;g_threads[0].state=TH_DONE;me1_yield();abort();}\nint main(void){')
code=code.replace(' puts("COOPERATIVE_REAL_HELPER_GUARDS_PASS',r' lift_yield_quota=4096;lift_quota_left=1;g_current_idx=-1;g_main_state=TH_RUNNING;g_threads[0].state=TH_RUNNABLE;memset(&g_threads[0].ctx,0,sizeof(ThreadCtx));g_threads[0].ctx.sp=(uintptr_t)(g_threads[0].host_stack+HOST_STACK_SIZE);g_threads[0].ctx.gpr[11]=(uintptr_t)cooperative_peer;unsigned long long yields=lift_quota_yields;cache_call(0x20);assert(cooperative_ran && lift_quota_yields==yields+1 && g_current_idx==-1 && lift_quota_left==4096);'+ '\n puts("COOPERATIVE_REAL_HELPER_GUARDS_PASS')
(O/'context.S').write_text((P/'runtime/bare/threads.S').read_text().split('// C -> guest')[0])
# Exercise actual sampling callback at the production cadence, including nested dispatch.
code=code.replace('void recomp_note_target(uint64_t x,unsigned long n){(void)x;(void)n;}', 'static unsigned callbacks;\nvoid recomp_note_target(uint64_t x,unsigned long n){assert(n==65536);callbacks++;cache_jump(0x20);(void)x;}')
code=code.replace(' /* Actual cooperative helper;', ' recomp_lookup_calls=65535;recomp_sample_enabled=1;unsigned olddiag=diag_calls;unsigned qsave=lift_quota_left;cache_call(0x20);recomp_sample_enabled=0;assert(callbacks==1 && recomp_lookup_calls==65537 && diag_calls==olddiag+2 && lift_quota_left==qsave);\n /* Actual cooperative helper;')
(O/'candidate.c').write_text(code)

results=[]
def run(n,cmd,qemu=False):
 start=time.monotonic();p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=60);(O/(n+'.log')).write_text(p.stdout+p.stderr);results.append(dict(name=n,returncode=p.returncode,command=list(map(str,cmd)),seconds=time.monotonic()-start));print(n,p.returncode,(p.stdout+p.stderr)[-1800:],flush=True);assert p.returncode==0,n
base=['-no-pie','-O2','-pthread','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-DLIFT_INDIRECT_CACHE','-I'+str(S),'-I'+str(P/'runtime/bare'),'-I'+str(O),'-I'+str(R/'out/night-20261201/immutable-fastpath')]
run('candidate-build',['aarch64-linux-gnu-gcc','-static',*base,O/'candidate.c',P/'runtime/bare/guest_context.c',O/'context.S',B/'cache-fixture.S',O/'bare_dispatch_guest.S',R/'out/night-20261201/indirect-hash/dispatch_gen.o','-Wl,--gc-sections','-o',T/'candidate'])
run('candidate',['qemu-aarch64-static','-cpu','max',T/'candidate'])
(O/'results.json').write_text(json.dumps(dict(task='T1800',tests=results),indent=2))
