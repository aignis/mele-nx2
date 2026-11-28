# Bytewise live state contracts for Bink/Oodle/spin/fast-HLE with host rebind.
from pathlib import Path
import ast,subprocess,json
r=Path(__file__).resolve().parents[2];out=r/'out/t72_cpu/final/boundaries';out.mkdir(parents=True,exist_ok=True)
parsed=ast.parse((r/'tests/spin_yield/run_contract.py').read_text());scope={}
exec(compile(ast.Module(body=[n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name in ('snapshot','seed_gpr')],type_ignores=[]),'<snapshot>','exec'),scope)
snapshot,seed=scope['snapshot'],scope['seed_gpr']
a='#include "guest_context_asm.h"\n.text\n'
for name,target in [('bink','me1_bink_not_started_yield'),('oodle','me1_oodle_hle'),('spin','lift_spin_yield_asm'),('fast','_recomp_call_shim'),('fixed720','fixed720_adapter')]:
 a+=f'.global probe_{name}\nprobe_{name}:\n sub sp,sp,#2400\n'+snapshot(1600)
 a+=''.join(seed(i) for i in range(31))
 a+=' adrp x16,.Lpatterns\n add x16,x16,:lo12:.Lpatterns\n'+''.join(f' ldr q{i},[x16,#{i*16}]\n' for i in range(32))
 a+=' mov x16,#0xa0000000\n msr nzcv,x16\n mov x16,#0x400000\n msr fpcr,x16\n mov x16,#0x9f\n msr fpsr,x16\n ldr x28,[sp,#1600]\n mov x26,#1024\n mov x18,#0xdead\n'
 if name=='fast':a+=' mov x0,#0\n mov x1,#0x1000\n'
 a+=seed(16)+snapshot(0)+f' stp x30,xzr,[sp,#-16]!\n bl {target}\n ldr x30,[sp],#16\n'+snapshot(800)
 a+=' stp x16,x30,[sp,#-16]!\n bl _recomp_guest_context_v2\n eor x16,x16,x18\n cbz x16,90f\n brk #0x823\n90:\n ldp x16,x30,[sp],#16\n'
 ignored=[18]
 if name=='oodle':ignored+=list(range(8))
 if name=='fast':ignored+=list(range(8))+[16,17]
 for i in ignored:a+=f' ldr x16,[sp,#{800+8*i}]\n str x16,[sp,#{8*i}]\n'
 if name in ('oodle','fast'):
  a+=' mov x16,#123\n str x16,[sp,#152]\n ldr x16,[sp,#208]\n add x16,x16,#8\n str x16,[sp,#208]\n'
 a+=' mov x0,#0\n add x1,sp,#800\n mov x2,#0\n1:\n ldr x3,[sp,x2]\n ldr x4,[x1,x2]\n cmp x3,x4\n b.ne 2f\n add x2,x2,#8\n cmp x2,#800\n b.lo 1b\n b 3f\n2:\n mov x0,x2\n add x0,x0,#1\n3:\n str x0,[sp,#1592]\n'+snapshot(1600,True)+' ldr x0,[sp,#1592]\n add sp,sp,#2400\n ret\n'
a+='fixed720_adapter:\n stp x0,x30,[sp,#-16]!\n bl lift_fixed720_stub\n ldp x0,x30,[sp],#16\n ret\n.global lift_fixed720_probe\n.set lift_fixed720_probe, fast_host\n'
a+='.global me1_yield,lift_spin_yield_c,me1_oodle_decompress_guest,fast_host\n'
a+='me1_yield:\nlift_spin_yield_c:\nme1_oodle_decompress_guest:\nfast_host:\n stp x29,x30,[sp,#-16]!\n bl rebind\n'
a+=''.join(f' movi v{i}.16b,#0xa5\n' for i in range(32))
a+=''.join(f' mov x{i},#{0xab00+i}\n' for i in range(19))
a+=' msr fpcr,xzr\n msr fpsr,xzr\n msr nzcv,xzr\n mov x18,#0xdead\n adrp x0,host_result\n ldr x0,[x0,:lo12:host_result]\n ldp x29,x30,[sp],#16\n ret\n'
a+='.section .rodata\n.p2align 4\n.Lpatterns:\n'+''.join(' .byte '+','.join(str((i*17+j*7+1)&255) for j in range(16))+'\n' for i in range(32))
(out/'probe.S').write_text(a)
c=r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "guest_context.h"
_Thread_local unsigned lift_quota_left=1,lift_native_spin_left=1;
_Thread_local int lift_preemptive_mode;
uint64_t host_result=123;
unsigned lift_fast_hle_enabled=1,lift_hle_limit,lift_fast_trace_left,lift_fast_diag_block,lift_fast_hle_calls;
void *lift_fast_heap_stats_ptr;
uint64_t lift_fast_plt_base=0x1000,lift_fast_tbl_count=1;
extern void fast_host(void);
void *lift_fast_tbl[]={fast_host};
static LiftGuestContext ctx;
static unsigned calls;
void rebind(void){calls++;lift_guest_context_activate(&ctx);}
void host_shim_hit(void*a,void*b,void*c){(void)a;(void)b;((uint64_t*)c)[304/8]=123;rebind();}
void me1_dispatch_external_c(void*a,void*b,void*c){(void)a;(void)b;(void)c;abort();}
extern int probe_bink(void*),probe_oodle(void*),probe_spin(void*),probe_fast(void*),probe_fixed720(void*);
int main(void){
 unsigned char *arena=calloc(1,0x2676230);if(!arena)abort();
 *(uint64_t*)(arena+0x2676228)=0x1d3ce14;
 int (*p[])(void*)={probe_bink,probe_oodle,probe_spin,probe_fast,probe_fixed720};
 for(unsigned i=0;i<5;i++){
  lift_guest_context_activate(NULL);unsigned before=calls;
  int bad=p[i](arena);if(bad||calls!=before+1){printf("FAIL mode=%u offset=%d calls=%u\n",i,bad,calls);return 1;}
 }
 // Tagged fallback enters the full bridge after the host rejects the fast path.
 lift_fast_tbl[0]=(void*)((uintptr_t)fast_host|1);host_result=~(uint64_t)0;
 lift_guest_context_activate(NULL);
 int fallback=probe_fast(arena);if(fallback){printf("FAIL fast-fallback offset=%d\n",fallback);return 3;}
 *(uint64_t*)(arena+0x2676228)=0;
 unsigned before=calls;int bad=probe_bink(arena);
 if(bad||calls!=before){printf("FAIL no-yield offset=%d\n",bad);return 2;}
 puts("BOUNDARIES_PASS Bink/yield/no-yield Oodle spin fast-HLE live GPR/SIMD/NZCV/FPCR/FPSR/SP; x18 TLS");
}
'''
(out/'probe.c').write_text(c)
bridge=subprocess.check_output(['python3',str(r/'scripts/gen_fast_trampoline.py')],input=(r/'runtime/bare/trampoline.S').read_text(),text=True);(out/'trampoline.S').write_text(bridge)
cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-DLIFT_CONTEXT_ASSERT','-DLIFT_CONTEXT_POISON','-I'+str(r/'runtime/bare'),str(out/'probe.c'),str(out/'probe.S'),str(out/'trampoline.S')]+[str(r/x) for x in ['runtime/bare/guest_context.S','runtime/bare/guest_context.c','runtime/bare/bink_yield.S','runtime/bare/oodle_hle.S','runtime/switch/source/lift_spin_yield.S','runtime/switch/source/lift_fixed720_probe.S']]+['-o',str(out/'probe')]
x=subprocess.run(cmd,capture_output=True,text=True);(out/'build.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
x=subprocess.run(['qemu-aarch64-static','-cpu','max',str(out/'probe')],capture_output=True,text=True,timeout=30);(out/'run.log').write_text(x.stdout+x.stderr);print(x.returncode,x.stdout,x.stderr);assert x.returncode==0
(out/'results.json').write_text(json.dumps(dict(rc=x.returncode,stdout=x.stdout,command=cmd),indent=2))
