import subprocess,tempfile
from pathlib import Path
T=Path(__file__).resolve().parent;O=T.parents[1]/'out/t1018';O.mkdir(parents=True,exist_ok=True)
s=(T/'snapshot.S').read_text().split('\n.text\n.global t1018_body_')[0];macros=s[:s.index('.global')]
a=macros+''' .global abi_run
abi_run:
 save
 sub sp,sp,#16
 str x0,[sp]
 adrp x0,input
 add x0,x0,:lo12:input
 sub sp,sp,#800
 mov x1,sp
 mov x2,#100
1: ldr x3,[x0],#8
 str x3,[x1],#8
 subs x2,x2,#1
 b.ne 1b
 restore
 ldr x16,[sp]
 cbz x16,2f
 cmp x16,#1
 b.eq 3f
 msr nzcv,x15
 bl __wrap__recomp_call_shim
 b 4f
2: msr nzcv,x15
 bl __wrap__fn_0x736500
 b 4f
3: msr nzcv,x15
 bl __wrap__fn_0x1619f30
4: save
 mov x0,sp
 bl check
 restore
 add sp,sp,#16
 restore
 ret
'''
for sym in ['_fn_0x736500','_fn_0x1619f30','_recomp_call_shim']:
 target=('t1018_body_'+sym[6:]) if sym.startswith('_fn_0x') else '__real_'+sym
 a+=f'.global {target}\n{target}:\n ldr x19,[x28,x26]\n add x26,x26,#8\n ret\n'
a+='''.global t1018_enter
.global t1018_leave
t1018_enter:
t1018_leave:
 mov x0,#0
 mov x1,#1
 mov x8,#8
 mov x15,#15
 mov x16,#16
 mov x17,#17
 msr nzcv,xzr
 msr fpcr,xzr
 msr fpsr,xzr
 movi v0.16b,#0
 movi v7.16b,#0
 movi v16.16b,#0
 movi v31.16b,#0
 ret
.section .note.GNU-stack,"",%progbits
'''
c=r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct {uint64_t x[31],sp,nzcv,fpcr,fpsr,pad;unsigned char q[32][16];} Snap;
Snap input;uint64_t arena[1024];unsigned checks;
void check(Snap*s){
 for(int i=0;i<30;i++){uint64_t expected=i==19?0xc001:input.x[i]+(i==26?8:0);if(s->x[i]!=expected){printf("BAD x%d %lx %lx\n",i,s->x[i],expected);exit(1);}}
 if(s->nzcv!=input.nzcv||s->fpcr!=input.fpcr||s->fpsr!=input.fpsr||memcmp(s->q,input.q,sizeof s->q)){puts("BAD flags/fp/simd");exit(1);}checks++;
}
void abi_run(unsigned);
int main(void){for(int i=0;i<31;i++)input.x[i]=0x12340000+i;arena[512]=0xc001;arena[513]=0xbad;input.x[28]=(uintptr_t)arena;input.x[26]=4096;input.x[15]=input.nzcv=0xa0000000;input.fpcr=0x400000;input.fpsr=0x8000000;memset(input.q,0x5a,sizeof input.q);for(int i=0;i<3;i++){input.x[16]=i;abi_run(i);}printf("PASS ABI snapshots=%u GPR x0-x29, Q0-Q31, LR, NZCV, FPCR/FPSR, guest rsp +8 exactly once\n",checks);return checks!=3;}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'wrappers.S').write_text(s);(p/'test.S').write_text(a);(p/'test.c').write_text(c)
 subprocess.run(['aarch64-linux-gnu-gcc','-static','-O2',str(p/'test.c'),str(p/'test.S'),str(p/'wrappers.S'),'-o',str(O/'abi-test')],check=True)
 run=subprocess.run(['qemu-aarch64-static',str(O/'abi-test')],capture_output=True,text=True,timeout=15)
 (O/'abi-qemu.log').write_text(run.stdout+run.stderr);print(run.stdout,run.stderr);assert run.returncode==0
