"""Thor-only full-state probes; OFF expands to the original bridge."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
macro=['#ifdef T2819_DIAG','.macro BPROBE event, offset=0','    sub sp,sp,#800']
for i in range(0,30,2):macro.append(f'    stp x{i},x{i+1},[sp,#{i*8}]')
macro += ['    str x30,[sp,#240]','    mrs x16,nzcv','    str x16,[sp,#248]','    mrs x16,fpcr','    str x16,[sp,#256]','    mrs x16,fpsr','    str x16,[sp,#264]']
for i in range(0,32,2):macro.append(f'    stp q{i},q{i+1},[sp,#{272+i*16}]')
macro += [r'    mov x0,#\event','    ldr x1,[sp,#8]','    add x2,sp,#800',r'    add x2,x2,#\offset','    bl t2819_probe']
for i in range(0,32,2):macro.append(f'    ldp q{i},q{i+1},[sp,#{272+i*16}]')
macro += ['    ldr x16,[sp,#264]','    msr fpsr,x16','    ldr x16,[sp,#256]','    msr fpcr,x16','    ldr x16,[sp,#248]','    msr nzcv,x16']
for i in range(0,30,2):macro.append(f'    ldp x{i},x{i+1},[sp,#{i*8}]')
macro += ['    ldr x30,[sp,#240]','    add sp,sp,#800','.endm','#else','.macro BPROBE event, offset=0','.endm','#endif']
s=s.replace('.text','.text\n'+'\n'.join(macro),1)
s=s.replace('.macro HLE_RETURN','.macro HLE_RETURN traced=0',1)
s=s.replace('    ret\n.endm',r'''#ifdef T2819_DIAG
    .if \traced
    BPROBE 5
    add sp,sp,#48
    .endif
#endif
    ret
.endm''',1)
s=s.replace('_recomp_call_shim:\n','_recomp_call_shim:\n#ifdef T2819_DIAG\n    sub sp,sp,#48\n    BPROBE 1\n#endif\n',1)
s=s.replace('.Lfast_success:\n','.Lfast_success:\n    BPROBE 2,624\n',1)
s=s.replace('    and x1, x29, #0x7fffffffffffffff\n    mov x0, xzr','    BPROBE 3,624\n    and x1, x29, #0x7fffffffffffffff\n    mov x0, xzr',1)
s=s.replace('    add sp, sp, #16\n    ret','    add sp, sp, #16\n    BPROBE 5\n#ifdef T2819_DIAG\n    add sp,sp,#48\n#endif\n    ret',1)
s=s.replace('    HLE_RETURN\n.global _recomp_dispatch_external','    HLE_RETURN 1\n.global _recomp_dispatch_external',1)
s=s.replace('cntpct_el0','cntvct_el0')
Path(sys.argv[2]).write_text(s)
