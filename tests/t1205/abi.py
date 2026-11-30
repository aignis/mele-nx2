from pathlib import Path
import subprocess
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;O=R/'out/t1205';P=R/'runtime/switch/profiler'
def snapshot():
 s=[]
 for i in range(0,30,2):s+=[f'stp x{i},x{i+1},[sp,#{i*8}]']
 s+=['str x30,[sp,#240]','mrs x9,nzcv','mrs x10,fpcr','mrs x11,fpsr','stp x9,x10,[sp,#248]','str x11,[sp,#264]']
 for i in range(0,32,2):s+=[f'stp q{i},q{i+1},[sp,#{272+i*16}]']
 return s
def restore():
 s=[]
 for i in range(0,32,2):s+=[f'ldp q{i},q{i+1},[sp,#{272+i*16}]']
 s+=['ldp x9,x10,[sp,#248]','ldr x11,[sp,#264]','msr nzcv,x9','msr fpcr,x10','msr fpsr,x11']
 for i in range(0,30,2):s+=[f'ldp x{i},x{i+1},[sp,#{i*8}]']
 s+=['ldr x30,[sp,#240]'];return s
s=['.text','.global abi_test','abi_test:','sub sp,sp,#800',*snapshot(),'sub sp,sp,#1600']
for i in range(32):s+=[f'movi v{i}.16b,#{i+1}']
for i in range(31):s+=[f'mov x{i},#{i+101}']
s+=['cmp x0,x1',*snapshot(),*restore(),'stp x29,x30,[sp,#-16]!','bl pf_bridge','.word 3,0','.quad 42','ldp x29,x30,[sp],#16','add sp,sp,#800',*snapshot(),'mov x1,sp','sub x0,sp,#800','mov x2,#784','bl compare','add sp,sp,#800',*restore(),'add sp,sp,#800','ret']
# Adversarial AAPCS event handler, with nested C-compatible reentry through bridge.
s+=['.data','.global pf_enabled','pf_enabled: .word 1','.text','.global pf_event','pf_event:','stp x29,x30,[sp,#-16]!','cmp x0,#99','b.eq L_clobber','mov x0,#99','stp x29,x30,[sp,#-16]!','bl pf_bridge','.word 99,0','.quad 0','ldp x29,x30,[sp],#16','L_clobber:']
for i in range(19):s+=[f'mov x{i},#57005']
for i in list(range(8))+list(range(16,32)):s+=[f'movi v{i}.16b,#171']
for i in range(8,16):s+=[f'mov v{i}.d[1],x0']
s+=['cmp x0,#0','msr fpsr,x0','ldp x29,x30,[sp],#16','ret','.section .note.GNU-stack,"",%progbits']
(O/'abi.S').write_text('\n'.join(s)+'\n')
(O/'abi.c').write_text('#include <assert.h>\n#include <string.h>\n#include <stdio.h>\nvoid abi_test(void);void compare(void*a,void*b,unsigned n){assert(!memcmp(a,b,n));}int main(void){abi_test();puts("PASS GPR0-30 SIMD0-31 NZCV FPCR FPSR SP memory and nested bridge");}')
for name,cmd in [('abi-build.log',['aarch64-linux-gnu-gcc','-static','-O2',str(O/'abi.c'),str(O/'abi.S'),str(P/'bridge.S'),'-o',str(O/'abi')]),('abi-qemu.log',['qemu-aarch64-static',str(O/'abi')])]:
 p=subprocess.run(cmd,capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);print(name,p.stdout,p.stderr);assert not p.returncode

(O/'abi-off.S').write_text((O/'abi.S').read_text().replace('pf_enabled: .word 1','pf_enabled: .word 0'))
for name,cmd in [('abi-off-build.log',['aarch64-linux-gnu-gcc','-static','-O2',str(O/'abi.c'),str(O/'abi-off.S'),str(P/'bridge.S'),'-o',str(O/'abi-off')]),('abi-off-qemu.log',['qemu-aarch64-static',str(O/'abi-off')])]:
 p=subprocess.run(cmd,capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert not p.returncode,p.stderr
print('PASS OFF bridge ABI')
