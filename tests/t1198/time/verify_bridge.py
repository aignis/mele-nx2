from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parents[3];T=R/'tests/t1198/time';O=R/'out/t1198/time-verify';O.mkdir(parents=True,exist_ok=True)
b=Path('/home/icasula/e1-t1198-poll-trace/out/t1198/build/dispatch_guest.S');base=Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/project/runtime/bare')
fixture=(R/'tests/arm64/indirect/fixture.S').read_text();a=fixture.index('.macro UART');z=fixture.index('.endm',a)+len('.endm');fixture=fixture[:a]+'.macro UART ch\n.endm'+fixture[z:]
# Capture the returned state too, before the C caller can clobber it.
fixture=fixture.replace('    adrp x1, sp_after','    CAPTURE\n    adrp x1, sp_after')
# Compare every SIMD lane, all guest volatile GPRs, NZCV, FPCR and FPSR
# across the whole bridge, including nested observer invocations.
extra=['.bss','.balign 16','.global snapshot_before','snapshot_before: .zero 608','.global snapshot_after','snapshot_after: .zero 608','.text']
def snapshot(label):
 v=['adrp x1,'+label,'add x1,x1,:lo12:'+label]
 for i in range(0,32,2):v+=[f'stp q{i},q{i+1},[x1,#{i*16}]']
 for i in range(8,16):v+=[f'str x{i},[x1,#{512+(i-8)*8}]']
 for i,reg in enumerate(['nzcv','fpcr','fpsr']):v+=[f'mrs x2,{reg}',f'str x2,[x1,#{576+i*8}]']
 return '\n'.join(v)+'\n'
fixture=fixture.replace('    bl \\helper',snapshot('snapshot_before')+'    bl \\helper\n'+snapshot('snapshot_after'))
fixture+='\n'+'\n'.join(extra)+'\n'
(O/'fixture.S').write_text(fixture)
main=(R/'tests/arm64/indirect/main.c').read_text();a=main.index('static void puts_uart');z=main.index('static void hex',a);main=main[:a]+'static void puts_uart(const char*s){fputs(s,stdout);}\n'+main[z:];a=main.index('static void finish');z=main.index('void test_main',a);main=main[:a]+'static void finish(unsigned code){exit(code);}\n'+main[z:];main=main.replace('    state();','    state(); extern unsigned char snapshot_before[600], snapshot_after[600]; for(unsigned i=0;i<600;i++) check(\"complete bridge snapshot\",snapshot_after[i],snapshot_before[i]);');main='#include <stdio.h>\n#include <stdlib.h>\n'+main+'\nint main(void){test_main();return 0;}\n'
(O/'main.c').write_text(main)
s=['.text','.global me1_diag_block','me1_diag_block: ret','.bss','.balign 16','ctx: .zero 1024','.text','.global _recomp_guest_context_v2','_recomp_guest_context_v2:','adrp x16,ctx','add x16,x16,:lo12:ctx','ret']
# Both observer C entry points are adversarial legal AAPCS callees.
for name in ['poll_enter','time_hook']:
 s+=['.global '+name,name+':']
 if name=='poll_enter':s+=['str x1,[x0]']
 else:s+=['ldr x1,[x0]']
 for i in range(8,16):s+=[f'mov x{i},#0xdead']
 for i in list(range(8))+list(range(16,32)):s+=[f'movi v{i}.16b,#0xab']
 for i in range(8,16):s+=[f'mov v{i}.d[1],x8']
 s+=['mov x8,#1','msr fpsr,x8','cmp x8,#0','ret']
s+=['fail: brk #7','.section .note.GNU-stack,"",@progbits']
(O/'stubs.S').write_text('\n'.join(s)+'\n')
(O/'observer.S').write_text((T/'observer.S').read_text()+'\n.global poll_leave_bridge\n.set poll_leave_bridge,time_bridge_1\n')
c=['aarch64-linux-gnu-gcc','-O2','-static','-I'+str(base),str(O/'main.c'),str(O/'fixture.S'),str(O/'stubs.S'),str(b),str(O/'observer.S'),'-o',str(O/'bridge-test')]
p=subprocess.run(c,capture_output=True,text=True);(O/'build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run(['/usr/bin/qemu-aarch64-static',str(O/'bridge-test')],capture_output=True,text=True,timeout=20);(O/'qemu.log').write_text(p.stdout+p.stderr);print(p.stdout);assert p.returncode==0
(O/'result.json').write_text(json.dumps(dict(result='PASS',checks=['all 32 SIMD registers, every lane, entry and return','x8 through x15, entry and return','FPCR and FPSR','entry and returned guest registers','NZCV','SIMD lower and upper bank representatives','balanced SP','ABI volatile clobber','nested indirect calls','jump','external fallback']),indent=2))
