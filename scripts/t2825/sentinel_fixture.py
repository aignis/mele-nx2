"""Exercise the full 128 bits of all vectors in an actual trampoline object.

Generates an ABI adversary and probe; callback recursion deliberately changes
the active guest context. Production runtime functions are not substituted by
this test: its scope is the selected bridge's save/restore contract only.
"""
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path('/mnt/v/masseffect/me1-sw2')
scalar = len(sys.argv)>2
out = root / 'out/t2825/sentinels'
out.mkdir(parents=True, exist_ok=True)
trampoline = Path(sys.argv[1])
asm = ['.text', '.global bridge_probe', 'bridge_probe:',
       'stp x19,x20,[sp,#-288]!', *[f'stp x{i},x{i+1},[sp,#{(i-19)*8}]' for i in range(21,31,2)],
       *[f'stp q{i},q{i+1},[sp,#{96+(i-8)*16}]' for i in range(8,16,2)],
       'mrs x16,fpcr','mrs x17,fpsr','stp x16,x17,[sp,#224]',
       'mov x29,x0','mov x16,sp','str x16,[x29,#792]',
       'mov x16,#0x7cab','str x16,[sp,#272]',
       'mov x16,#0x1400000','msr fpcr,x16','mov x16,#0x8000000','add x16,x16,#0x9f','msr fpsr,x16',
       *[f'ldp q{i},q{i+1},[x29,#{i*16}]' for i in range(0,32,2)],
       *[f'mov x{i},#{i}' for i in range(0,29)],
       'mov x0,#42','mov x1,#0x1000','mov x26,#0x100',
       'mov x16,#0xa0000000','msr nzcv,x16','mov x16,#16',
       'bl _recomp_call_shim','.global probe_return','probe_return:',
       *[f'stp q{i},q{i+1},[x29,#{i*16}]' for i in range(0,32,2)],
       *[f'str x{i},[x29,#{512+i*8}]' for i in range(31)],
       'mrs x16,nzcv','str x16,[x29,#760]',
       'mov x16,sp','str x16,[x29,#768]',
       'mrs x16,fpcr','str x16,[x29,#776]','mrs x16,fpsr','str x16,[x29,#784]',
       'ldr x16,[sp,#272]','str x16,[x29,#800]',
       'ldp x16,x17,[sp,#224]','msr fpcr,x16','msr fpsr,x17',
       *[f'ldp q{i},q{i+1},[sp,#{96+(i-8)*16}]' for i in range(8,16,2)],
       *[f'ldp x{i},x{i+1},[sp,#{(i-19)*8}]' for i in range(21,31,2)],
       'ldp x19,x20,[sp],#288','mov x0,#0','ret',
       '.global host_shim_hit','host_shim_hit:',
       'stp x19,x30,[sp,#-32]!','mov x19,x2',
       'bl adversary_callback',
       *[f'movi v{i}.16b,#0xee' for i in range(32)],
       'msr fpcr,xzr','msr fpsr,xzr',
       'mov x0,#0x1234','str x0,[x19,#304]','stp xzr,xzr,[x19,#312]',
       'ldp x19,x30,[sp],#32','ret',
       '.global _recomp_guest_context_v2','_recomp_guest_context_v2:',
       'adrp x16,active_context','ldr x16,[x16,:lo12:active_context]','ret']
if scalar:
    position=asm.index('bl _recomp_call_shim')
    asm[position:position]=['mov x21,#0','mov x22,#3','adrp x23,packet_size','ldr x23,[x23,:lo12:packet_size]',
                            'adrp x24,packet_dst','ldr x24,[x24,:lo12:packet_dst]']
    position=asm.index('mov x0,#0x1234')
    asm[position:position+3]=['mov x0,x19','bl fixture_full_writer']
    asm+=['.global __aarch64_read_tp','__aarch64_read_tp:','mrs x0,tpidr_el0','ret']
(out / 'probe.S').write_text('\n'.join(asm)+'\n')
c = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
uint64_t lift_fast_threadid(uint8_t *g,uint64_t a,uint64_t b,uint64_t c){return 0x1234;}
unsigned lift_fast_diag_block,lift_fast_hle_enabled,lift_fast_trace_left,lift_hle_limit;
int *lift_fast_heap_stats_ptr;
uintptr_t lift_fast_tbl[16]; uint64_t lift_fast_plt_base,lift_fast_tbl_count;
uint8_t contexts[2][1024]; void *active_context=contexts[0];
struct record { uint64_t vec[64],gpr[31],nzcv,sp,fpcr,fpsr,sp_before,canary; };
extern int bridge_probe(struct record *);
extern char probe_return;
static struct record inner;
static unsigned mode,depth;
static void seed(struct record *r,unsigned salt){
 memset(r,0,sizeof *r);
 for(unsigned i=0;i<64;i++)r->vec[i]=((i&1)?0xeeee000000000000ull:0x1111000000000000ull)+i*0x123456789ull+salt;
}
void adversary_callback(void){
 if(mode==1 && !depth){++depth;seed(&inner,123);bridge_probe(&inner);--depth;active_context=contexts[1];}
}
void me1_dispatch_external_c(void){abort();}
void lift_stub_common(void){abort();}
static int check(struct record *r,unsigned salt){
 struct record expected;seed(&expected,salt);
 if(memcmp(expected.vec,r->vec,sizeof r->vec))return 1;
 for(unsigned i=0;i<31;i++){
  /* The existing fast selector uses x0-x7/x16-x18 as host scratch before
   * HLE_SAVE. Guest GPRs are x8-x15 and x19-x28; x29/LR must also survive. */
  if(i<8 || (i>=16 && i<=18))continue;
  uint64_t want=i;
  if(i==0)want=42;if(i==1)want=0x1000;if(i==19)want=0x1234;
  if(i==26)want=0x108;if(i==29)want=(uintptr_t)r;if(i==30)want=(uintptr_t)&probe_return;
  if(r->gpr[i]!=want){fprintf(stderr,"GPR %u got=%llx want=%llx\n",i,(unsigned long long)r->gpr[i],(unsigned long long)want);return 2;}
 }
 if(r->nzcv!=0xa0000000 || r->sp!=r->sp_before || (r->sp&15) || r->canary!=0x7cab ||
    r->fpcr!=0x1400000 || r->fpsr!=0x800009f)return 3;
 return 0;
}
int main(void){
 for(mode=0;mode<4;mode++){
  lift_fast_hle_enabled=(mode>=2);lift_fast_diag_block=(mode==3);
  lift_fast_plt_base=0x1000;lift_fast_tbl_count=1;lift_fast_tbl[0]=(uintptr_t)lift_fast_threadid;

  struct record outer;seed(&outer,0);active_context=contexts[0];bridge_probe(&outer);
  int rc=check(&outer,0);if(!rc && mode==1)rc=check(&inner,123);
  if(rc){fprintf(stderr,"FAIL mode=%u code=%d\n",mode,rc);return rc;}
  /* Verify that checking both halves catches a corrupted upper vector bit. */
  outer.vec[63]^=1;if(check(&outer,0)!=1)return 4;
  printf("PASS mode=%u v0-v31=128bits GPR NZCV FPCR FPSR SP canary return negative-control\n",mode);
 }
 return 0;
}
'''
(out / 'probe.c').write_text(c)
extra=[]
if scalar:
    hooks=Path(sys.argv[2])
    writer=Path(sys.argv[3])
    objcopy='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy'
    exposed=out/'hooks-test.o'
    subprocess.run([objcopy,'--globalize-symbol=native_progress_count','--globalize-symbol=g_hle_depth',
                    str(hooks),str(exposed)],check=True)
    baseline=root/'out/t1958-rebuild/objects/runtime/sw_gnm_driver.o'
    renamed=out/'baseline-test.o'
    subprocess.run([objcopy,'--redefine-sym','me1_gnm_dispatch=baseline_gnm_dispatch',
                    '--redefine-sym','me1_gnm_flips=baseline_gnm_flips',
                    '--redefine-sym','lift_pm4_execute_packet=baseline_pm4_execute_packet',str(baseline),str(renamed)],check=True)
    fiber_object=root/'out/t1931-thor133/objects/sw_threads_asm.o'
    extra=[str(exposed),str(writer),str(renamed),str(fiber_object)]
    c=c.replace('unsigned lift_fast_diag_block', '''
int pf_enabled;
unsigned lift_light_gnm_enabled=1;
const char *lift_light_gnm_tbl[16]={"sceGnmDrawIndexAuto"};
extern _Thread_local unsigned lift_preemptive_mode,g_hle_depth[];
extern _Thread_local uint64_t native_progress_count;
uint64_t packet_size=7,packet_dst=0x1000;
uint8_t arena[131072],reference[131072];uint8_t *guest=arena;
_Thread_local unsigned lift_sync_depth;
_Thread_local const void *lift_sync_stack[16];
static unsigned full_calls;
int baseline_gnm_dispatch(const char *,const uint64_t *,uint64_t *);
void fixture_full_writer(uint64_t *frame){full_calls++;baseline_gnm_dispatch("sceGnmDrawIndexAuto",frame,frame+38);}
void unexpected(void){abort();}
#define STUB(n) void n(void){unexpected();}
STUB(lift_gnm_submit_hook) STUB(lift_pm4_batch_commit_next) STUB(lift_pm4_batch_discard)
STUB(lift_pm4_batch_prepare) STUB(lift_service_owner_enter) STUB(lift_service_owner_leave)
STUB(me1_direct_top) STUB(me1_equeue_signal_flip) STUB(me1_heap_top) STUB(me1_log)
STUB(me1_puts) STUB(mutexLock) STUB(mutexUnlock) STUB(sh)
unsigned lift_fast_diag_block''')
    c=c.replace('uint64_t lift_fast_plt_base,lift_fast_tbl_count;', 'uint64_t lift_fast_plt_base=0x1000,lift_fast_tbl_count=1;')
    c=c.replace('void adversary_callback(void){', '''
struct fiber_context { uint64_t gpr[12],sp,nzcv,vec[64],fpcr,fpsr; };
static struct fiber_context owner_ctx,other_ctx;
static _Alignas(16) uint8_t fiber_stack[65536];
extern void ctx_switch(struct fiber_context *,struct fiber_context *);
static void fiber_entry(void){
 seed(&inner,123);bridge_probe(&inner);active_context=contexts[1];
 ctx_switch(&other_ctx,&owner_ctx);abort();
}
void adversary_callback(void){
 if(mode==11 && !depth){
  ++depth;memset(&other_ctx,0,sizeof other_ctx);
  other_ctx.gpr[11]=(uintptr_t)fiber_entry;other_ctx.sp=(uintptr_t)(fiber_stack+sizeof fiber_stack);
  ctx_switch(&owner_ctx,&other_ctx);--depth;return;
 }
''')
    c=c.replace('if(i==19)want=0x1234;', 'if(i==19)want=(packet_size==7 && packet_dst)?0:UINT64_MAX;')
    c=c.replace('if(i==26)want=0x108;', 'if(i==21)want=0;if(i==22)want=3;if(i==23)want=packet_size;if(i==24)want=packet_dst;if(i==26)want=0x108;')
    c=c.replace('for(mode=0;mode<4;mode++){
  lift_fast_hle_enabled=(mode>=2);lift_fast_diag_block=(mode==3);
  lift_fast_plt_base=0x1000;lift_fast_tbl_count=1;lift_fast_tbl[0]=(uintptr_t)lift_fast_threadid;
', '''for(mode=0;mode<12;mode++){
  lift_light_gnm_enabled=1;lift_fast_trace_left=0;lift_light_gnm_tbl[0]="sceGnmDrawIndexAuto";
  pf_enabled=0;lift_preemptive_mode=0;native_progress_count=0;g_hle_depth[0]=0;full_calls=0;
  packet_size=7;packet_dst=0x1000;
  if(mode==1 || mode==11)g_hle_depth[0]=1;
  if(mode==2)pf_enabled=1;
  if(mode==3)lift_preemptive_mode=1;
  if(mode==4){lift_preemptive_mode=1;native_progress_count=1;}
  if(mode==5){lift_preemptive_mode=1;native_progress_count=1023;}
  if(mode==6)lift_light_gnm_enabled=0;
  if(mode==7)lift_fast_trace_left=1;
  if(mode==8)lift_light_gnm_tbl[0]=0;
  if(mode==9)packet_size=6;
  if(mode==10)packet_dst=0;
  memset(arena,0xa5,sizeof arena);memcpy(reference,arena,sizeof arena);
  uint64_t args[38]={0},ret;args[5]=packet_dst;args[4]=packet_size;args[3]=3;
  guest=reference;baseline_gnm_dispatch("sceGnmDrawIndexAuto",args,&ret);guest=arena;
''')
    c=c.replace('if(!rc && mode==1)rc=check(&inner,123);','if(!rc && (mode==1 || mode==11))rc=check(&inner,123);')
    c=c.replace('if(rc){fprintf', '''if(!rc && memcmp(arena,reference,sizeof arena))rc=5;
  unsigned expected_full=(mode==0 || mode==4 || mode==9 || mode==10)?0:((mode==1 || mode==11)?2:1);
  if(!rc && full_calls!=expected_full)rc=6;
  if(!rc && g_hle_depth[0]!=((mode==1 || mode==11)?1u:0u))rc=7;
  if(!rc && mode==4 && native_progress_count!=2)rc=8;
  if(rc){fprintf''')
    (out/'probe.c').write_text(c)
binary = out / 'probe'
command = ['aarch64-linux-gnu-gcc','-O2','-fno-pie','-no-pie',str(out/'probe.c'),str(out/'probe.S'),
           str(trampoline),*extra,'-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-o',str(binary)]
p = subprocess.run(command,capture_output=True,text=True)
(out / 'build.log').write_text(p.stdout+p.stderr)
if p.returncode:
    raise SystemExit(p.stdout+p.stderr)
with open('/tmp/me1-build/qemu-bank.lock','w') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    q=subprocess.run(['qemu-aarch64-static','-cpu','max','-L','/usr/aarch64-linux-gnu',str(binary)],
                     capture_output=True,text=True,timeout=60)
(out / 'qemu.log').write_text(q.stdout+q.stderr)
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
report=dict(status='PASS' if q.returncode==0 else 'FAIL',returncode=q.returncode,command=command,
            inputs={str(p):sha(p) for p in (trampoline,Path(__file__),out/'probe.c',out/'probe.S',binary,*map(Path,extra))},
            scope=('Actual Switch bridge/hooks/writers and retained ctx_switch assembly; synthetic callback/context scaffolding, not full scheduler or Horizon execution.' if scalar else
                   'Bridge ABI adversary; synthetic context binding/callback, no production scheduler or GNM coverage.'))
if scalar:
    report['original_objects']={str(p):sha(p) for p in (hooks,writer,baseline,fiber_object)}
(out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
print(q.stdout+q.stderr)
raise SystemExit(q.returncode)
