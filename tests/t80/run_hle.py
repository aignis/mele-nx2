"""Real dispatcher and stack bridge; nested callbacks, rebind, live state and poisoned x18."""
import ast,json,subprocess,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);imports=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=False)
# Reuse the initialized800B architectural snapshot and full-width GPR patterns.
parsed=ast.parse((root/'tests/spin_yield/run_contract.py').read_text());scope={}
exec(compile(ast.Module(body=[n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name in ('snapshot','seed_gpr')],type_ignores=[]),'<snapshot helpers>','exec'),scope)
snapshot,seed=scope['snapshot'],scope['seed_gpr']
a='.text\n.global bridge_probe\nbridge_probe:\n sub sp,sp,#2400\n'+snapshot(1600)
a+=''.join(seed(i) for i in range(31))
a+=' adrp x16,.Lpatterns\n add x16,x16,:lo12:.Lpatterns\n'
a+=''.join(f' ldr q{i},[x16,#{i*16}]\n' for i in range(32))
a+=' mov x16,#0xa0000000\n msr nzcv,x16\n mov x16,#0x400000\n msr fpcr,x16\n mov x16,#0x9f\n msr fpsr,x16\n'
a+=' ldr x28,[sp,#1600]\n ldr x26,[sp,#1608]\n sub x26,x26,#8\n str xzr,[x28,x26]\n adrp x0,outer_shim\n add x0,x0,:lo12:outer_shim\n mov x1,#0x1000\n'+seed(16)
a+=' mov x18,#0xdead\n'
a+=snapshot(0)+' stp x30,xzr,[sp,#-16]!\n bl _recomp_call_shim\n ldr x30,[sp],#16\n'+snapshot(800)
a+=' stp x16,x30,[sp,#-16]!\n bl _recomp_guest_context_v2\n eor x16,x16,x18\n cbz x16,91f\n brk #0x823\n91:\n ldp x16,x30,[sp],#16\n ldr x16,[sp,#944]\n str x16,[sp,#144]\n'
# Legitimate outputs: guest RAX and exactly one consumed guest return word.
a+=' movz x16,#0xdef0\n movk x16,#0x9abc,lsl #16\n movk x16,#0x5678,lsl #32\n movk x16,#0x1234,lsl #48\n str x16,[sp,#152]\n ldr x16,[sp,#208]\n add x16,x16,#8\n str x16,[sp,#208]\n'
a+=' adrp x16,outer_mode\n ldr w16,[x16,:lo12:outer_mode]\n cbz w16,1f\n movz x16,#0x400a,lsl #48\n str x16,[sp,#256]\n str xzr,[sp,#264]\n1:\n'
a+=' mov x0,#0\n add x1,sp,#800\n mov x2,#0\n2:\n ldr x3,[sp,x2]\n ldr x4,[x1,x2]\n cmp x3,x4\n b.ne 3f\n add x2,x2,#8\n cmp x2,#800\n b.lo 2b\n b 4f\n3:\n mov x0,#1\n4:\n str x0,[sp,#1592]\n'+snapshot(1600,True)+' ldr x0,[sp,#1592]\n add sp,sp,#2400\n ret\n'
for name,shim,site in [('inner_guest','inner_shim',0x10001000),('leaf_guest','leaf_shim',0x20001000)]:
 a+=f'.global {name}\n{name}:\n stp x29,x30,[sp,#-16]!\n bl lift_spin_yield_asm\n mov x16,#0xc00000\n msr fpcr,x16\n msr fpsr,xzr\n movz x16,#0x4022,lsl #48\n fmov d0,x16\n adrp x0,{shim}\n add x0,x0,:lo12:{shim}\n mov x1,#{site&65535}\n movk x1,#{site>>16},lsl #16\n sub x26,x26,#8\n str xzr,[x28,x26]\n bl _recomp_call_shim\n bl _recomp_guest_context_v2\n strb wzr,[x16,#0x9c]\n strb wzr,[x16,#0x9d]\n strb wzr,[x16,#0x9e]\n add x26,x26,#8\n ldp x29,x30,[sp],#16\n ret\n'
a+='.section .rodata\n.p2align 4\n.Lpatterns:\n'+''.join(' .byte '+','.join(str((i*17+j*7+1)&255) for j in range(16))+'\n' for i in range(32))
threaded='--threaded' in sys.argv
if threaded:a=a.replace(' adrp x16,outer_mode\n ldr w16,[x16,:lo12:outer_mode]', ' mrs x16,tpidr_el0\n add x16,x16,:tprel_hi12:outer_mode\n add x16,x16,:tprel_lo12_nc:outer_mode\n ldr w16,[x16]')
(out/'probe.S').write_text(a)
c=(root/'tests/hle_reentry/contract.c').read_text().replace('static unsigned failures,depth,max_depth,outer_mode,crossings;','static unsigned failures,depth,max_depth,crossings;\nunsigned outer_mode;')
runtime=(root/'runtime/switch/source/lift_threads.c').read_text()
def function(name):
 begin=runtime.index('void '+name+'(');depth=0
 for pos in range(runtime.index('{',begin),len(runtime)):
  if runtime[pos]=='{':depth+=1
  elif runtime[pos]=='}':
   depth-=1
   if not depth:return runtime[begin:pos+1]
c=c.replace('unsigned lift_yield_quota=4096,lift_quota_left', 'unsigned lift_yield_quota=4096;\n_Thread_local unsigned lift_quota_left')
c=c.replace('/* PRODUCTION_QUOTA_AND_DEPTH */', '_Thread_local int lift_preemptive_mode;\n_Thread_local unsigned lift_native_spin_left=64;\nstatic unsigned native_backoff_rounds;\nstatic void native_progress(const char *x){(void)x;}\nstatic void native_backoff(void){}\n/* PRODUCTION_QUOTA_AND_DEPTH */')
c=c.replace('/* PRODUCTION_QUOTA_AND_DEPTH */','\n'.join(function(n) for n in ('lift_hle_enter','lift_hle_leave','lift_quota_tick','lift_spin_yield_c')))
clobber=[f'movi v{i}.16b,#0xa5' for i in range(32)]+[f'mov x{i},#{0xab00+i}' for i in range(19)]+['msr fpcr,xzr','msr fpsr,xzr','msr nzcv,xzr']
regs=','.join(json.dumps(x) for x in ([f'x{i}' for i in range(19)]+[f'v{i}' for i in range(32)]+['cc','memory']))
c=c.replace('/* AGGRESSIVE_CLOBBER */','__asm__ volatile('+json.dumps('\n'.join(clobber))+' ::: '+regs+');');
if threaded:
 c='#include <pthread.h>\n'+c
 c=c.replace('static unsigned failures,depth,max_depth,crossings;', 'static _Thread_local unsigned failures,depth,max_depth,crossings;').replace('unsigned outer_mode;', '_Thread_local unsigned outer_mode;')
 c=c.replace('static const uint64_t *live_args[4];','static _Thread_local const uint64_t *live_args[4];').replace('static LiftGuestContext rebound;', 'static _Thread_local LiftGuestContext rebound;').replace('static unsigned rebound_once;', 'static _Thread_local unsigned rebound_once;')
 c=c.replace('unsigned long long lift_quota_yields,lift_quota_skipped_hle;', '_Thread_local unsigned long long lift_quota_yields,lift_quota_skipped_hle;').replace('static unsigned g_hle_depth[THREAD_MAX+1];','static _Thread_local unsigned g_hle_depth[THREAD_MAX+1];')
 c=c.replace('int main(void){','static void *reentry_worker(void *id){').replace('bridge_probe(guest,0x80000)','bridge_probe(guest,0x40000+((uintptr_t)id)*0x40000)').replace('return failures?1:0;', 'return (void*)(uintptr_t)(failures?1:0);')
 c+='\nint main(void){pthread_t t[2];void *v;for(uintptr_t i=0;i<2;i++)if(pthread_create(t+i,0,reentry_worker,(void*)i))abort();for(unsigned i=0;i<2;i++){pthread_join(t[i],&v);if(v)abort();}puts("REENTRY_TWO_THREADS_PASS");return 0;}\n'
(out/'fixture.c').write_text(c)
math=(root/'runtime/bare/libm_shims.c').read_text();assert 'extern uint8_t guest[];' in math;(out/'libm.c').write_text(math.replace('extern uint8_t guest[];','extern uint8_t *guest;'))
reports=[]
for name,bridge,expected in [('positive',root/'runtime/bare/trampoline.S',0)]:
 exe=out/name;cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-pthread','-O2','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-DLIFT_CONTEXT_POISON','-DLIFT_CONTEXT_ASSERT','-I'+str(root/'runtime/bare'),'-I'+str(root/'runtime/switch/source'),'-I'+str(imports),str(out/'fixture.c'),str(out/'libm.c'),str(out/'probe.S'),str(bridge),str(root/'runtime/bare/guest_call.S'),str(root/'runtime/bare/guest_context.c'),str(root/'runtime/bare/guest_context.S'),str(root/'runtime/switch/source/lift_dispatch.c'),str(root/'runtime/switch/source/lift_spin_yield.S'),'-Wl,--gc-sections','-o',str(exe)]
 with (out/(name+'-build.log')).open('w') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
 if r.returncode:raise RuntimeError('build failed: '+str(out/(name+'-build.log')))
 r=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe)],capture_output=True,text=True,timeout=20);(out/(name+'.log')).write_text(r.stdout+r.stderr);print(name,r.returncode,r.stdout[-1800:],flush=True)
 assert r.returncode==expected
 reports.append(dict(name=name,rc=r.returncode,expected=expected,exe_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),stdout=r.stdout))
(out/'results.json').write_text(json.dumps(reports,indent=2)+'\n')
