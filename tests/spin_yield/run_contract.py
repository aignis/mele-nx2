"""Generate an assembly register contract and build/run positive + negative controls."""
import json, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(root/'tools'))
from rewrite_spin_yield import rewrite
out=Path(sys.argv[1]); out.mkdir(parents=True,exist_ok=False)

def snapshot(base, restore=False):
 a=[]
 for i in range(30): a.append(f' {"ldr" if restore else "str"} x{i},[sp,#{base+i*8}]')
 a.append(f' {"ldr" if restore else "str"} x30,[sp,#{base+240}]')
 if not restore: a.append(f' str xzr,[sp,#{base+248}]')
 # SIMD offsets exceed pair encoding range: use a scratch base, already saved.
 a.append(f' add x16,sp,#{base+256}')
 for i in range(0,32,2): a.append(f' {"ldp" if restore else "stp"} q{i},q{i+1},[x16,#{i*16}]')
 for k,r in enumerate(('nzcv','fpcr','fpsr')):
  a += [f' ldr x16,[sp,#{base+768+k*8}]',f' msr {r},x16'] if restore else [f' mrs x16,{r}',f' str x16,[sp,#{base+768+k*8}]']
 if not restore: a.extend((' mov x16,sp',f' str x16,[sp,#{base+792}]'))
 a.append(f' ldr x16,[sp,#{base+128}]')
 return '\n'.join(a)+'\n'
a='.text\n.global register_probe\nregister_probe:\n sub sp,sp,#2400\n'+snapshot(1600)
def seed_gpr(i):
 return ''.join(f' {"movz" if lane==0 else "movk"} x{i},#{part+i},lsl #{lane*16}\n' for lane,part in enumerate((0x1100,0x2200,0x3300,0x4400)))
a+=''.join(seed_gpr(i) for i in range(31))
a+=' adrp x16,.Lregister_patterns\n add x16,x16,:lo12:.Lregister_patterns\n'
a+=''.join(f' ldr q{i},[x16,#{i*16}]\n' for i in range(32))
a+=' mov x16,#0xa0000000\n msr nzcv,x16\n mov x16,#0x400000\n msr fpcr,x16\n mov x16,#0x9f\n msr fpsr,x16\n'
a+=seed_gpr(16)  # restore a full 64-bit scratch pattern after system-register setup
a+=snapshot(0)+' stp x30,xzr,[sp,#-16]!\n bl lift_spin_yield_asm\n ldr x30,[sp],#16\n'+snapshot(800)
a+=' mov x0,#0\n add x1,sp,#800\n mov x2,#0\n1:\n ldr x3,[sp,x2]\n ldr x4,[x1,x2]\n cmp x3,x4\n b.ne 2f\n add x2,x2,#8\n cmp x2,#800\n b.lo 1b\n b 3f\n2:\n mov x0,#1\n3:\n str x0,[sp,#1592]\n'+snapshot(1600,True)+' ldr x0,[sp,#1592]\n add sp,sp,#2400\n ret\n'
# Real rewritten spin, exited by another cooperative context after quota expires.
spin='spin_loop:\n add x1,x1,#1\n ldr w0,[x28]\n cbz w0,spin_loop\n'
spin,sites=rewrite(spin); assert sites
# Cut fallthrough with ret outside loop.
a+=' .global spin_wait\nspin_wait:\n stp x28,x30,[sp,#-16]!\n mov x28,x0\n mov x1,#0\n'+spin+' mov x0,x1\n ldp x28,x30,[sp],#16\n ret\n'
a+='.section .rodata\n.p2align 4\n.Lregister_patterns:\n'
a+=''.join(' .byte '+','.join(str((reg*17+lane*7+1)&255) for lane in range(16))+'\n' for reg in range(32))
(out/'probe.S').write_text(a)
c=r'''
#define _XOPEN_SOURCE 700
#include <ucontext.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static ucontext_t mainctx,worker;
static char stack[65536];
#define THREAD_MAX 2
#define LIFT_DIAG_PRINTF(...) ((void)0)
static unsigned calls,switches;
unsigned lift_yield_quota;
#define quota lift_yield_quota
static int g_started=1,g_current_idx=-1,runnable=1;
_Thread_local unsigned lift_preemptive_mode;
_Thread_local unsigned lift_native_spin_left=64;
static unsigned g_hle_depth[THREAD_MAX+1];
unsigned long long lift_quota_yields,lift_quota_skipped_hle;
static int has_runnable_other(int current) {(void)current;return runnable;}
_Thread_local unsigned lift_quota_left __attribute__((visibility("hidden")))=0xffffffffu;
static volatile unsigned flag;
static int active;
static void me1_yield(void) {++switches;if(active) swapcontext(&mainctx,&worker);}
/* PRODUCTION_QUOTA_BODY */
void lift_spin_yield_c(void *g,uint64_t a,uint64_t b,uint64_t c) {
 (void)g;(void)a;(void)b;(void)c;
 ++calls;
 lift_quota_tick();
 /* AGGRESSIVE_CLOBBER */
}
static void work(void) {flag=1;}
static void prepare_worker(void) {
 flag=0;getcontext(&worker);worker.uc_stack.ss_sp=stack;
 worker.uc_stack.ss_size=sizeof(stack);worker.uc_link=&mainctx;makecontext(&worker,work,0);
}
extern int register_probe(void);
extern unsigned long spin_wait(volatile unsigned *);
int main(int argc,char **argv) {
 quota=atoi(argv[1]);
 lift_quota_left=3;lift_quota_tick(); /* C dispatch + asm consume one shared quota */
 if(register_probe() || calls || lift_quota_left!=1) {puts("fast register FAIL");return 1;}
 puts("FAST bytewise x0-x30/q0-q31/NZCV/FPCR/FPSR/SP PASS; C calls=0");
 prepare_worker();active=1;lift_quota_left=1;
 if(register_probe() || calls!=1 || switches!=1 || !flag || lift_quota_left!=quota) {puts("slow register FAIL");return 1;}
 active=0;
 unsigned before=switches;
 g_started=0;lift_quota_left=0;
 if(register_probe() || switches!=before || lift_quota_left!=quota) return 3;
 g_started=1;runnable=0;lift_quota_left=1;
 if(register_probe() || switches!=before) return 4;
 runnable=1;g_hle_depth[0]=1;lift_quota_left=1;
 if(register_probe() || switches!=before || lift_quota_skipped_hle!=1) return 5;
 g_hle_depth[0]=0;unsigned saved=quota;quota=0;lift_quota_left=1;
 if(register_probe() || switches!=before || lift_quota_left!=0xffffffffu) return 6;
 if(register_probe() || switches!=before || lift_quota_left!=0xfffffffeu) return 7;
 quota=saved;
 puts("PRODUCTION quota C/asm sharing + zero/start/HLE/runnable guards PASS");
 lift_preemptive_mode=1;lift_quota_left=17;unsigned before_calls=calls;
 if(register_probe() || lift_quota_left!=17 || calls!=before_calls || switches!=before)return 8;
 lift_native_spin_left=1;
 if(register_probe() || calls!=before_calls+1 || lift_quota_left!=17 || switches!=before)return 9;
 lift_preemptive_mode=0;
 puts("NATIVE ISB/slow escalation preserves all guest state and leaves TLS quota unchanged");
 puts("SLOW bytewise x0-x30/q0-q31/NZCV/FPCR/FPSR/SP PASS; worker yield=1");
 prepare_worker();active=1;calls=switches=0;lift_quota_left=quota;
 unsigned long iterations=spin_wait(&flag);active=0;
 if(!flag||switches!=1||calls!=1||iterations!=quota) return 2;
 printf("PASS cooperative worker quota=%u iterations=%lu fast_hits=%u slow_calls=%u\n",quota,iterations,quota-1,calls);
 return 0;
}

'''
# Exercise every vector lane and every caller-saved integer register, not just
# the one register used by the historical negative-control fixture.
clobber=[f'movi v{i}.16b,#0xa5' for i in range(32)]
clobber += [f'mov x{i},#{0xab00+i}' for i in range(19)]
clobber += ['msr fpcr,xzr','msr fpsr,xzr','msr nzcv,xzr']
asm=json.dumps('\n'.join(clobber))
registers=','.join(json.dumps(x) for x in ([f'x{i}' for i in range(19)]+[f'v{i}' for i in range(32)]+['cc','memory']))
c=c.replace('/* AGGRESSIVE_CLOBBER */','__asm__ volatile('+asm+' ::: '+registers+');')
runtime=(root/'runtime/switch/source/lift_threads.c').read_text()
begin=runtime.index('void lift_quota_tick(void) {');pos=begin;depth=0;started=False
for pos in range(begin,len(runtime)):
 if runtime[pos]=='{':depth+=1;started=True
 elif runtime[pos]=='}':
  depth-=1
  if started and not depth:break
c=c.replace('/* PRODUCTION_QUOTA_BODY */',runtime[begin:pos+1])
(out/'probe.c').write_text(c)
stub=(root/'runtime/switch/source/lift_spin_yield.S').read_text()
results=[]
for name,src,expect in [('positive',stub,0),('negative-fast-nzcv',stub.replace('    msr nzcv,x16','    nop',1),1),('negative-fast-gpr',stub.replace('    ldp x16,x17,[sp]','    nop',1),1),('negative-simd',stub.replace('ldp q30,q31,[sp,#672]','ldr q30,[sp,#672]'),1),('negative-fpcr',stub.replace('msr fpcr,x1','nop'),1),('negative-fpsr',stub.replace('msr fpsr,x2','nop'),1)]:
 (out/'stub.S').write_text(src)
 exe=out/name
 subprocess.run(['aarch64-linux-gnu-gcc','-static','-O2',str(out/'probe.c'),str(out/'probe.S'),str(out/'stub.S'),'-o',str(exe)],check=True)
 for quota in ([4096,1000] if expect==0 else [4096]):
  r=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe),str(quota)],capture_output=True,text=True,timeout=20)
  print(name,quota,r.returncode,r.stdout.strip(),flush=True)
  results.append(dict(name=name,quota=quota,rc=r.returncode,stdout=r.stdout)); assert r.returncode==expect
(out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
