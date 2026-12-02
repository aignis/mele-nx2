from pathlib import Path
import subprocess,json,re,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/indirect-cache-two-way';T=Path('/tmp/me1-build/t1870');B=R/'out/night-20261201/indirect-counter'
s=(O/'candidate.S').read_text();needle='#endif\n    .endm\n    .macro CACHE_STORE';assert s.count(needle)==1
s=s.replace(needle,'#endif\n    b cache_reject_target\n    .endm\n    .macro CACHE_STORE')
(O/'boundary-candidate.S').write_text(s)
f=(B/'cache-fixture.S').read_text()
f=f.replace(' mov x1,#101',' adrp x16,seed_regs\n add x16,x16,:lo12:seed_regs\n mov x1,#101')
for i in list(range(1,16))+list(range(17,30)):f=f.replace(' mov x%d,#%d'%(i,i*101),' ldr x%d,[x16,#%d]'%(i,i*8))
f=f.replace(' mov x16,#0xa0000000',' adrp x16,flag_seed\n ldr x16,[x16,:lo12:flag_seed]')
f=f.replace(' mrs x16,fpcr',' mov x16,sp\n adrp x17,expected_sp\n str x16,[x17,:lo12:expected_sp]\n mrs x16,fpcr')
f=f.replace('cache_target:\n stp x16,x17,[sp,#-16]!', 'cache_target:\n stp x16,x17,[sp,#-16]!\n add x16,sp,#16\n adrp x17,captured_sp\n str x16,[x17,:lo12:captured_sp]')
f+='''
.global cache_reject_target
cache_reject_target:
 adrp x16,rejected
 mov x17,#1
 str x17,[x16,:lo12:rejected]
 // Restore seeded x17 before the shared capture; only x16 is scratch.
 adrp x16,seed_regs
 ldr x17,[x16,:lo12:seed_regs+136]
 b cache_target
'''
# Do not hide an x17 clobber on rejection: use stack to preserve actual incoming x17.
f=f.replace(' adrp x16,rejected\n mov x17,#1\n str x17,[x16,:lo12:rejected]\n // Restore seeded x17 before the shared capture; only x16 is scratch.\n adrp x16,seed_regs\n ldr x17,[x16,:lo12:seed_regs+136]', ' stp x16,x17,[sp,#-16]!\n adrp x16,rejected\n mov x17,#1\n str x17,[x16,:lo12:rejected]\n ldp x16,x17,[sp],#16')
(O/'boundary-fixture.S').write_text(f)
c=r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
struct Capture {uint64_t x[31],nzcv,fpcr,fpsr;unsigned char q[32][16];} captured;
uint64_t expected_lr,test_context[128],expected_sp,captured_sp,seed_regs[31],flag_seed,rejected;
unsigned lift_fast_diag_block,recomp_sample_enabled;
_Thread_local unsigned lift_preemptive_mode,lift_quota_left;
extern uint64_t recomp_indirect_packed_cache[4096];
extern char _start;extern void cache_target(void),cache_call(uint64_t),cache_jump(uint64_t);
uint64_t recomp_lookup_guest(uint64_t x){abort();}
uint64_t lift_diag_block(uint64_t x){abort();}
void _recomp_dispatch_external(void){abort();}
static uint64_t rng=0x9e3779b97f4a7c15ULL;
static uint64_t random64(void){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
int main(void){
 uint64_t row=((uint64_t)((uintptr_t)cache_target-(uintptr_t)&_start)<<32)|0x20;
 assert((uintptr_t)cache_target>(uintptr_t)&_start && (uintptr_t)cache_target-(uintptr_t)&_start<UINT32_MAX);
 unsigned cases=0;
 for(unsigned seed=0;seed<8;seed++)for(unsigned flag=0;flag<16;flag++)for(unsigned branch=0;branch<2;branch++)for(unsigned kind=0;kind<13;kind++){
  for(unsigned i=0;i<31;i++)seed_regs[i]=random64();flag_seed=(uint64_t)flag<<28;
  memset(recomp_indirect_packed_cache,0,32768);recomp_indirect_packed_cache[32]=row;
  lift_fast_diag_block=kind==1;recomp_sample_enabled=kind==2;lift_preemptive_mode=kind==7;lift_quota_left=kind==5?0:kind==6?1:kind==8?UINT32_MAX:2;
  uint64_t target=kind==4?0x100000020ULL:kind==10?0:0x20; // same low32/hash bucket; must reject full-width mismatch
  if(kind==3)recomp_indirect_packed_cache[32]=row^1;
  if(kind==4){unsigned h=(target^(target>>12))&4095;recomp_indirect_packed_cache[h]=row;}
  if(kind==0)recomp_indirect_packed_cache[32]=0x20; // zero offset rejection
  if(kind==9){recomp_indirect_packed_cache[32]=row^1;recomp_indirect_packed_cache[2048+32]=row;}
  if(kind==10){recomp_indirect_packed_cache[0]=0;recomp_indirect_packed_cache[2048]=(row&~0xffffffffULL);}
  if(kind==11){recomp_indirect_packed_cache[32]=0x20;recomp_indirect_packed_cache[2048+32]=row;}
  if(kind==12){recomp_indirect_packed_cache[32]=row^1;recomp_indirect_packed_cache[2048+32]=row^2;}
  rejected=0;memset(&captured,0,sizeof captured);
  uintptr_t before,after;asm volatile("mov %0,sp":"=r"(before));
  if(branch)cache_jump(target);else cache_call(target);
  asm volatile("mov %0,sp":"=r"(after));
  assert(before==after && captured_sp==expected_sp && !(captured_sp&15));
  assert(captured.x[0]==target && captured.x[30]==expected_lr);
  for(unsigned i=1;i<30;i++)if(i!=16)assert(captured.x[i]==seed_regs[i]);
  assert(captured.nzcv==flag_seed && captured.fpcr==0x400000 && captured.fpsr==0x10);
  for(unsigned q=0;q<32;q++)for(unsigned b=0;b<16;b++)assert(captured.q[q][b]==q+1);
  int miss=kind<7||kind==12;assert(rejected==(uint64_t)miss);
  if(!miss)assert(captured.x[16]==(uintptr_t)cache_target);
  assert(lift_quota_left==(kind==5?0:kind==6?1:kind==7?2:kind==8?UINT32_MAX-1:kind>=9&&kind<=11?1:2));
  cases++;
 }
 printf("BOUNDARY_FULL_ABI_SP_PASS cases=%u seeds=8 NZCV=16 call+jump routes=13 primary/secondary/invalid/two-miss\n",cases);
}
'''
(O/'boundary.c').write_text(c)
results=[]
def run(n,cmd,negative=False):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,cwd=T,timeout=60);(O/(n+'.log')).write_text(p.stdout+p.stderr);print(n,p.returncode,flush=True);results.append({'name':n,'rc':p.returncode,'expected_failure':negative,'command':list(map(str,cmd))})
 assert (p.returncode!=0 if negative else p.returncode==0),(n,p.stderr[-1500:])
base=['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-DLIFT_INDIRECT_CACHE','-DLIFT_INDIRECT_PACKED_CACHE=1','-DLIFT_INDIRECT_HIT_PROLOGUE=1','-I'+str(O),O/'boundary.c',O/'boundary-fixture.S']
for mode in ['ON']:
 n='boundary-'+mode
 run('build-'+n,[*base,'-DLIFT_INDIRECT_TWO_WAY='+str(int(mode=='ON')),O/'boundary-candidate.S','-o',T/n]);run(n,['qemu-aarch64-static','-cpu','max',T/n])
mutants={
 'omit-restore':s.replace('    ldp x1,x2,[sp],#16','    add sp,sp,#16'),
 'clobber-x3':s.replace('    ldr x2,[x1,x16,lsl #3]','    mov x3,#0\n    ldr x2,[x1,x16,lsl #3]'),
 'clobber-x17':s.replace('    ldr x2,[x1,x16,lsl #3]','    mov x17,#0\n    ldr x2,[x1,x16,lsl #3]'),
 'wrong-stack':s.replace('    ldp x1,x2,[sp],#16','    ldp x1,x2,[sp],#32'),
 'low32-key':s.replace('    eor x16,x16,x0','    eor w16,w16,w0'),
 'omit-diag':s.replace('    cbnz w2,.Lcache_miss\\@','    nop',1),
 'clobber-flags':s.replace('    add x16,x1,x16','    adds x16,x1,x16',1)}
for n,m in mutants.items():
 assert m!=s;src=O/('mutant-'+n+'.S');src.write_text(m);exe=T/('mutant-'+n)
 run('build-mutant-'+n,[*base,'-DLIFT_INDIRECT_TWO_WAY=1',src,'-o',exe]);run('mutant-'+n,['qemu-aarch64-static','-cpu','max',exe],True)
(O/'boundary-results.json').write_text(json.dumps({'status':'PASS_FULL_ABI_REJECT_BOUNDARIES_AND_MUTANTS','cases_per_mode':3328,'seeds':8,'NZCV':16,'branches':2,'routes':13,'mutants_killed':len(mutants),'tests':results,'limits':['Reject-cut interception is a test-only branch after actual macro restore; does not replace real provider slow-route banks','Linux TLS; no Horizon exception delivery claim']},indent=2)+'\n')
