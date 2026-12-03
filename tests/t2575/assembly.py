"""Per-activation CTX832 bridge, full SIMD and FP state, no mailbox."""
from pathlib import Path
D=Path(__file__).resolve().parent
GUEST=list(range(8,17))+list(range(19,30))
def load(base):
 return [f'ldr q{i},[{base},#{256+16*i}]' for i in range(32)]+[f'ldr x16,[{base},#768]','msr fpcr,x16',f'ldr x16,[{base},#776]','msr fpsr,x16',f'ldr x16,[{base},#248]','msr nzcv,x16']+[f'ldr x{i},[{base},#{8*i}]' for i in GUEST if i!=16]+[f'ldr x16,[{base},#128]']
def save(base):
 return [f'str x{i},[{base},#{8*i}]' for i in GUEST]+[f'str q{i},[{base},#{256+16*i}]' for i in range(32)]+['mrs x16,nzcv',f'str x16,[{base},#248]','mrs x16,fpcr',f'str x16,[{base},#768]','mrs x16,fpsr',f'str x16,[{base},#776]']
def host_save():
 return ['sub sp,sp,#192']+[f'stp x{i},x{i+1},[sp,#{(i-18)*8}]' for i in range(18,30,2)]+['str x30,[sp,#96]']+[f'stp d{i},d{i+1},[sp,#{112+(i-8)*8}]' for i in range(8,16,2)]+['str x0,[sp,#176]','str x3,[sp,#184]']
def host_restore():
 return [f'ldp d{i},d{i+1},[sp,#{112+(i-8)*8}]' for i in range(8,16,2)]+[f'ldp x{i},x{i+1},[sp,#{(i-18)*8}]' for i in range(18,30,2)]+['ldr x30,[sp,#96]','add sp,sp,#192','ret']
def generate(O):
 adapter=(D.parent/'t2548/t1190/lift_cpp_decode_adapter.S').read_text().replace('lift_cpp_decode_guest_entry','t2575_guest_entry').replace('lift_cpp_decode_604110','c_1753e10').replace('#768','#800')
 adapter=adapter.replace('bl _recomp_guest_context_v2','mrs x9,fpcr\nstr x9,[sp,#768]\nmrs x9,fpsr\nstr x9,[sp,#776]\nbl _recomp_guest_context_v2')
 adapter=adapter.replace('ldp q0,q1,[sp,#256]','ldr x9,[sp,#768]\nmsr fpcr,x9\nldr x9,[sp,#776]\nmsr fpsr,x9\nldp q0,q1,[sp,#256]')
 (O/'adapter.S').write_text(adapter)
 asm=['.global _fn_0xe90700','.text','.arch armv8.4-a','.global t2575_dispatch','t2575_dispatch:']+host_save()+['mov x17,x0']+load('x17')+['ldr x0,[sp,#184]','bl _recomp_indirect_call','ldr x17,[sp,#176]']+save('x17')+['ldr x0,[x17,#128]']+host_restore()
 # Direct unselected fallback must not acquire indirect dispatch's context
 # materialization side effects, which do not exist on the original direct BL.
 asm+=['.global t2575_fallback','t2575_fallback:']+host_save()+['mov x17,x0']+load('x17')+['bl _fn_0xe90700','ldr x17,[sp,#176]']+save('x17')+['ldr x0,[x17,#128]']+host_restore()
 for name,target in [('run_original','_fn_0x1753e10'),('run_candidate','t2575_guest_entry')]:
  asm+=['.global '+name,name+':']+host_save()+['mov x17,x0']+load('x17')+['bl '+target,'ldr x17,[sp,#176]']+save('x17')+host_restore()
 asm+=['.global _recomp_guest_context_v2','_recomp_guest_context_v2:','add x16,x27,#0x70','ldr x16,[x28,x16]','ret']
 # Unmodified original caller/callee; the C candidate uses dispatch for guarded
 # fallback and unselected indirect targets. Reentry target is test-only guest ASM.
 for entry in ['0x1753e10','0xe90700']:asm += [(O/entry/'original.s').read_text()]
 asm += ['.global callback_guest','callback_guest:','str x30,[sp,#-16]!','movi v0.16b,#0x42','movi v16.16b,#0x73','movi v31.16b,#0x55','mov x16,#0x11','msr fpsr,x16','mov x16,#0x400000','msr fpcr,x16','mov x19,#1','ldr x16,[x28,x26]','add x26,x26,#8','ldr x30,[sp],#16','ret']
 # Reentrant callback invokes the candidate while an outer C activation is live.
 # Its own guest stack and object are initialized by the bank; RDI points to a
 # second object, whose low bit chooses the finite direct path.
 asm += ['.global reentrant_guest','reentrant_guest:','stp x30,x24,[sp,#-16]!','movz x24,#0x2000','movk x24,#1,lsl #16','bl t2575_guest_entry','mov x19,#1','ldr x24,[sp,#8]','ldp x30,x0,[sp],#16','ret']
 # Independent baseline for the nested guest call: same callback, original
 # function body rather than the candidate in the reference half of the bank.
 start=asm.index('.global reentrant_guest');end=len(asm)
 original=[x.replace('reentrant_guest','reentrant_guest_original').replace('bl t2575_guest_entry','bl _fn_0x1753e10') for x in asm[start:end]]
 asm+=original
 asm += ['.global _recomp_dispatch_external','_recomp_dispatch_external:','b callback_guest']
 (O/'bridge.S').write_text('\n'.join(asm)+'\n')


