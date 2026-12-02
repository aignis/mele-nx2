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
 # SIMD offsets exceed pair encoding range: use a scratch base, already saved.
 a.append(f' add x16,sp,#{base+256}')
 for i in range(0,32,2): a.append(f' {"ldp" if restore else "stp"} q{i},q{i+1},[x16,#{i*16}]')
 for k,r in enumerate(('nzcv','fpcr','fpsr')):
  a += [f' ldr x16,[sp,#{base+768+k*8}]',f' msr {r},x16'] if restore else [f' mrs x16,{r}',f' str x16,[sp,#{base+768+k*8}]']
 a.append(f' ldr x16,[sp,#{base+128}]')
 return '\n'.join(a)+'\n'
a='.text\n.global register_probe\nregister_probe:\n sub sp,sp,#2400\n'+snapshot(1600)
a+=''.join(f' mov x{i},#{100+i}\n' for i in range(30))
a+=''.join(f' movi v{i}.16b,#{i+1}\n' for i in range(32))
a+=' mov x16,#0xa0000000\n msr nzcv,x16\n mov x16,#0x400000\n msr fpcr,x16\n mov x16,#0x9f\n msr fpsr,x16\n'
a+=snapshot(0)+' stp x30,xzr,[sp,#-16]!\n bl lift_spin_yield_asm\n ldr x30,[sp],#16\n'+snapshot(800)
a+=' mov x0,#0\n add x1,sp,#800\n mov x2,#0\n1:\n ldr x3,[sp,x2]\n ldr x4,[x1,x2]\n cmp x3,x4\n b.ne 2f\n add x2,x2,#8\n cmp x2,#792\n b.lo 1b\n b 3f\n2:\n mov x0,#1\n3:\n str x0,[sp,#1592]\n'+snapshot(1600,True)+' ldr x0,[sp,#1592]\n add sp,sp,#2400\n ret\n'
# Real rewritten spin, exited by another cooperative context after quota expires.
spin='spin_loop:\n ldr w0,[x28]\n cbz w0,spin_loop\n'
spin,sites=rewrite(spin); assert sites
# Cut fallthrough with ret outside loop.
a+=' .global spin_wait\nspin_wait:\n stp x28,x30,[sp,#-16]!\n mov x28,x0\n'+spin+' ldp x28,x30,[sp],#16\n ret\n'
(out/'probe.S').write_text(a)
c=r'''
#define _XOPEN_SOURCE 700
#include <ucontext.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static ucontext_t mainctx,worker;
static char stack[65536];
static unsigned quota,left,ticks,switches;
static volatile unsigned flag;
static int active;
void lift_spin_yield_c(void *g,uint64_t a,uint64_t b,uint64_t c) {
 if(active) { ++ticks; if(--left==0) {left=quota; ++switches; swapcontext(&mainctx,&worker);} }
 __asm__ volatile("movi v31.16b,#0\n msr fpcr,xzr\n msr fpsr,xzr\n msr nzcv,xzr" ::: "v31","cc");
}
static void work(void) {flag=1;}
extern int register_probe(void);
extern void spin_wait(volatile unsigned *);
int main(int argc,char **argv) {
 if(register_probe()) {puts("register FAIL");return 1;}
 quota=left=atoi(argv[1]);
 getcontext(&worker); worker.uc_stack.ss_sp=stack;worker.uc_stack.ss_size=sizeof(stack);worker.uc_link=&mainctx;makecontext(&worker,work,0);
 active=1;spin_wait(&flag);active=0;
 if(!flag||switches!=1||ticks!=quota) return 2;
 printf("PASS all GPR/SIMD/NZCV/FPCR/FPSR; cooperative worker quota=%u ticks=%u\n",quota,ticks);
 return 0;
}
'''
(out/'probe.c').write_text(c)
stub=(root/'runtime/switch/source/lift_spin_yield.S').read_text()
results=[]
for name,src,expect in [('positive',stub,0),('negative-simd',stub.replace('ldp q30,q31,[sp,#672]','ldr q30,[sp,#672]'),1),('negative-fpcr',stub.replace('msr fpcr,x1','nop'),1),('negative-fpsr',stub.replace('msr fpsr,x2','nop'),1)]:
 (out/'stub.S').write_text(src)
 exe=out/name
 subprocess.run(['aarch64-linux-gnu-gcc','-static','-O2',str(out/'probe.c'),str(out/'probe.S'),str(out/'stub.S'),'-o',str(exe)],check=True)
 for quota in ([4096,1000] if expect==0 else [4096]):
  r=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe),str(quota)],capture_output=True,text=True,timeout=20)
  print(name,quota,r.returncode,r.stdout.strip(),flush=True)
  results.append(dict(name=name,quota=quota,rc=r.returncode,stdout=r.stdout)); assert r.returncode==expect
(out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
