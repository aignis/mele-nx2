/* Preserve all volatile registers, SIMD state and flags of the lifted guest. */
.text
.macro PROBE name, target, argreg, tag=0
.global \name
\name:
    sub sp, sp, #704
    stp x0,x1,[sp,#0]
    stp x2,x3,[sp,#16]
    stp x4,x5,[sp,#32]
    stp x6,x7,[sp,#48]
    stp x8,x9,[sp,#64]
    stp x10,x11,[sp,#80]
    stp x12,x13,[sp,#96]
    stp x14,x15,[sp,#112]
    stp x16,x17,[sp,#128]
    stp x18,x30,[sp,#144]
    mrs x0,nzcv
    mrs x1,fpcr
    mrs x2,fpsr
    stp x0,x1,[sp,#160]
    str x2,[sp,#176]
    stp q0,q1,[sp,#192]
    stp q2,q3,[sp,#224]
    stp q4,q5,[sp,#256]
    stp q6,q7,[sp,#288]
    stp q8,q9,[sp,#320]
    stp q10,q11,[sp,#352]
    stp q12,q13,[sp,#384]
    stp q14,q15,[sp,#416]
    stp q16,q17,[sp,#448]
    stp q18,q19,[sp,#480]
    stp q20,q21,[sp,#512]
    stp q22,q23,[sp,#544]
    stp q24,q25,[sp,#576]
    stp q26,q27,[sp,#608]
    stp q28,q29,[sp,#640]
    stp q30,q31,[sp,#672]
    mov x0,x28
    mov x1,\argreg
    mov x3,x24
    movz x2,#(\tag & 0xffff)
    movk x2,#((\tag >> 16) & 0xffff),lsl #16
    bl \target
    ldp q0,q1,[sp,#192]
    ldp q2,q3,[sp,#224]
    ldp q4,q5,[sp,#256]
    ldp q6,q7,[sp,#288]
    ldp q8,q9,[sp,#320]
    ldp q10,q11,[sp,#352]
    ldp q12,q13,[sp,#384]
    ldp q14,q15,[sp,#416]
    ldp q16,q17,[sp,#448]
    ldp q18,q19,[sp,#480]
    ldp q20,q21,[sp,#512]
    ldp q22,q23,[sp,#544]
    ldp q24,q25,[sp,#576]
    ldp q26,q27,[sp,#608]
    ldp q28,q29,[sp,#640]
    ldp q30,q31,[sp,#672]
    ldp x0,x1,[sp,#160]
    ldr x2,[sp,#176]
    msr nzcv,x0
    msr fpcr,x1
    msr fpsr,x2
    ldp x0,x1,[sp,#0]
    ldp x2,x3,[sp,#16]
    ldp x4,x5,[sp,#32]
    ldp x6,x7,[sp,#48]
    ldp x8,x9,[sp,#64]
    ldp x10,x11,[sp,#80]
    ldp x12,x13,[sp,#96]
    ldp x14,x15,[sp,#112]
    ldp x16,x17,[sp,#128]
    ldp x18,x30,[sp,#144]
    add sp,sp,#704
    ret
.endm
PROBE core_probe_entry_asm, core_probe_entry, x23
PROBE core_probe_resolver_asm, core_probe_resolver, x23
PROBE core_probe_iter_asm, core_probe_iter, x12
PROBE core_probe_lookup_18c6f05_asm, core_probe_lookup, x23, 0x18c6f05
PROBE core_probe_lookup_18c6fb1_asm, core_probe_lookup, x23, 0x18c6fb1
PROBE core_probe_lookup_18c7060_asm, core_probe_lookup, x23, 0x18c7060
PROBE core_probe_lookup_18c70fe_asm, core_probe_lookup, x23, 0x18c70fe
PROBE core_probe_lookup_18c71c6_asm, core_probe_lookup, x23, 0x18c71c6
PROBE core_probe_lookup_18c7207_asm, core_probe_lookup, x23, 0x18c7207
PROBE core_probe_lookup_18c724a_asm, core_probe_lookup, x23, 0x18c724a
PROBE core_probe_lookup_18c7286_asm, core_probe_lookup, x23, 0x18c7286

/* Variant of PROBE that also forwards guest RSI (x23) in x4. */
.macro PROBEQ name, target, argreg, tag=0
.global \name
\name:
    sub sp, sp, #704
    stp x0,x1,[sp,#0]
    stp x2,x3,[sp,#16]
    stp x4,x5,[sp,#32]
    stp x6,x7,[sp,#48]
    stp x8,x9,[sp,#64]
    stp x10,x11,[sp,#80]
    stp x12,x13,[sp,#96]
    stp x14,x15,[sp,#112]
    stp x16,x17,[sp,#128]
    stp x18,x30,[sp,#144]
    mrs x0,nzcv
    mrs x1,fpcr
    mrs x2,fpsr
    stp x0,x1,[sp,#160]
    str x2,[sp,#176]
    stp q0,q1,[sp,#192]
    stp q2,q3,[sp,#224]
    stp q4,q5,[sp,#256]
    stp q6,q7,[sp,#288]
    stp q8,q9,[sp,#320]
    stp q10,q11,[sp,#352]
    stp q12,q13,[sp,#384]
    stp q14,q15,[sp,#416]
    stp q16,q17,[sp,#448]
    stp q18,q19,[sp,#480]
    stp q20,q21,[sp,#512]
    stp q22,q23,[sp,#544]
    stp q24,q25,[sp,#576]
    stp q26,q27,[sp,#608]
    stp q28,q29,[sp,#640]
    stp q30,q31,[sp,#672]
    mov x0,x28
    mov x1,\argreg
    mov x3,x24
    mov x4,x23
    movz x2,#(\tag & 0xffff)
    movk x2,#((\tag >> 16) & 0xffff),lsl #16
    bl \target
    ldp q0,q1,[sp,#192]
    ldp q2,q3,[sp,#224]
    ldp q4,q5,[sp,#256]
    ldp q6,q7,[sp,#288]
    ldp q8,q9,[sp,#320]
    ldp q10,q11,[sp,#352]
    ldp q12,q13,[sp,#384]
    ldp q14,q15,[sp,#416]
    ldp q16,q17,[sp,#448]
    ldp q18,q19,[sp,#480]
    ldp q20,q21,[sp,#512]
    ldp q22,q23,[sp,#544]
    ldp q24,q25,[sp,#576]
    ldp q26,q27,[sp,#608]
    ldp q28,q29,[sp,#640]
    ldp q30,q31,[sp,#672]
    ldp x0,x1,[sp,#160]
    ldr x2,[sp,#176]
    msr nzcv,x0
    msr fpcr,x1
    msr fpsr,x2
    ldp x0,x1,[sp,#0]
    ldp x2,x3,[sp,#16]
    ldp x4,x5,[sp,#32]
    ldp x6,x7,[sp,#48]
    ldp x8,x9,[sp,#64]
    ldp x10,x11,[sp,#80]
    ldp x12,x13,[sp,#96]
    ldp x14,x15,[sp,#112]
    ldp x16,x17,[sp,#128]
    ldp x18,x30,[sp,#144]
    add sp,sp,#704
    ret
.endm

PROBE  list_probe_ctor_asm,            list_probe_ctor,  x26, 0x16b0c40
PROBEQ list_probe_query_16b3e70_asm,   list_probe_query, x26, 0x16b3e70
PROBEQ list_probe_query_16b54e0_asm,   list_probe_query, x26, 0x16b54e0
PROBE  scanner_vcall_asm,              scanner_vcall_probe, x23, 0x161ecbd
PROBE  fn_entry_16d3470_asm,           fn_entry_probe, x26, 0x16d3470
PROBE  fn_entry_17e3920_asm,           fn_entry_probe, x26, 0x17e3920
PROBE  fn_entry_1ae30f0_asm,           fn_entry_probe, x26, 0x1ae30f0

/* Variant that also forwards two more guest registers in x3/x4. */
.macro PROBE3 name, target, argreg, arg2, arg3, tag=0
.global \name
\name:
    sub sp, sp, #704
    stp x0,x1,[sp,#0]
    stp x2,x3,[sp,#16]
    stp x4,x5,[sp,#32]
    stp x6,x7,[sp,#48]
    stp x8,x9,[sp,#64]
    stp x10,x11,[sp,#80]
    stp x12,x13,[sp,#96]
    stp x14,x15,[sp,#112]
    stp x16,x17,[sp,#128]
    stp x18,x30,[sp,#144]
    mrs x0,nzcv
    mrs x1,fpcr
    mrs x2,fpsr
    stp x0,x1,[sp,#160]
    str x2,[sp,#176]
    stp q0,q1,[sp,#192]
    stp q2,q3,[sp,#224]
    stp q4,q5,[sp,#256]
    stp q6,q7,[sp,#288]
    stp q8,q9,[sp,#320]
    stp q10,q11,[sp,#352]
    stp q12,q13,[sp,#384]
    stp q14,q15,[sp,#416]
    stp q16,q17,[sp,#448]
    stp q18,q19,[sp,#480]
    stp q20,q21,[sp,#512]
    stp q22,q23,[sp,#544]
    stp q24,q25,[sp,#576]
    stp q26,q27,[sp,#608]
    stp q28,q29,[sp,#640]
    stp q30,q31,[sp,#672]
    mov x0,x28
    mov x1,\argreg
    mov x3,\arg2
    mov x4,\arg3
    movz x2,#(\tag & 0xffff)
    movk x2,#((\tag >> 16) & 0xffff),lsl #16
    bl \target
    ldp q0,q1,[sp,#192]
    ldp q2,q3,[sp,#224]
    ldp q4,q5,[sp,#256]
    ldp q6,q7,[sp,#288]
    ldp q8,q9,[sp,#320]
    ldp q10,q11,[sp,#352]
    ldp q12,q13,[sp,#384]
    ldp q14,q15,[sp,#416]
    ldp q16,q17,[sp,#448]
    ldp q18,q19,[sp,#480]
    ldp q20,q21,[sp,#512]
    ldp q22,q23,[sp,#544]
    ldp q24,q25,[sp,#576]
    ldp q26,q27,[sp,#608]
    ldp q28,q29,[sp,#640]
    ldp q30,q31,[sp,#672]
    ldp x0,x1,[sp,#160]
    ldr x2,[sp,#176]
    msr nzcv,x0
    msr fpcr,x1
    msr fpsr,x2
    ldp x0,x1,[sp,#0]
    ldp x2,x3,[sp,#16]
    ldp x4,x5,[sp,#32]
    ldp x6,x7,[sp,#48]
    ldp x8,x9,[sp,#64]
    ldp x10,x11,[sp,#80]
    ldp x12,x13,[sp,#96]
    ldp x14,x15,[sp,#112]
    ldp x16,x17,[sp,#128]
    ldp x18,x30,[sp,#144]
    add sp,sp,#704
    ret
.endm

PROBE3 tarray_write_asm, tarray_write_probe, x25, x15, x20, 0x161efd1
PROBE3 gate_759760_asm, gate_probe, x25, x13, x20, 0x161ef58

/* Variant forwarding six guest registers (no tag) for the enumerator call site. */
.macro PROBEV name, target, r1, r2, r3, r4, r5, r6
.global \name
\name:
    sub sp, sp, #704
    stp x0,x1,[sp,#0]
    stp x2,x3,[sp,#16]
    stp x4,x5,[sp,#32]
    stp x6,x7,[sp,#48]
    stp x8,x9,[sp,#64]
    stp x10,x11,[sp,#80]
    stp x12,x13,[sp,#96]
    stp x14,x15,[sp,#112]
    stp x16,x17,[sp,#128]
    stp x18,x30,[sp,#144]
    mrs x0,nzcv
    mrs x1,fpcr
    mrs x2,fpsr
    stp x0,x1,[sp,#160]
    str x2,[sp,#176]
    stp q0,q1,[sp,#192]
    stp q2,q3,[sp,#224]
    stp q4,q5,[sp,#256]
    stp q6,q7,[sp,#288]
    stp q8,q9,[sp,#320]
    stp q10,q11,[sp,#352]
    stp q12,q13,[sp,#384]
    stp q14,q15,[sp,#416]
    stp q16,q17,[sp,#448]
    stp q18,q19,[sp,#480]
    stp q20,q21,[sp,#512]
    stp q22,q23,[sp,#544]
    stp q24,q25,[sp,#576]
    stp q26,q27,[sp,#608]
    stp q28,q29,[sp,#640]
    stp q30,q31,[sp,#672]
    mov x0,x28
    mov x1,\r1
    mov x2,\r2
    mov x3,\r3
    mov x4,\r4
    mov x5,\r5
    mov x6,\r6
    bl \target
    ldp q0,q1,[sp,#192]
    ldp q2,q3,[sp,#224]
    ldp q4,q5,[sp,#256]
    ldp q6,q7,[sp,#288]
    ldp q8,q9,[sp,#320]
    ldp q10,q11,[sp,#352]
    ldp q12,q13,[sp,#384]
    ldp q14,q15,[sp,#416]
    ldp q16,q17,[sp,#448]
    ldp q18,q19,[sp,#480]
    ldp q20,q21,[sp,#512]
    ldp q22,q23,[sp,#544]
    ldp q24,q25,[sp,#576]
    ldp q26,q27,[sp,#608]
    ldp q28,q29,[sp,#640]
    ldp q30,q31,[sp,#672]
    ldp x0,x1,[sp,#160]
    ldr x2,[sp,#176]
    msr nzcv,x0
    msr fpcr,x1
    msr fpsr,x2
    ldp x0,x1,[sp,#0]
    ldp x2,x3,[sp,#16]
    ldp x4,x5,[sp,#32]
    ldp x6,x7,[sp,#48]
    ldp x8,x9,[sp,#64]
    ldp x10,x11,[sp,#80]
    ldp x12,x13,[sp,#96]
    ldp x14,x15,[sp,#112]
    ldp x16,x17,[sp,#128]
    ldp x18,x30,[sp,#144]
    add sp,sp,#704
    ret
.endm

PROBEV vcall_161e3f0_asm, vcall_161e3f0_probe, x26, x24, x23, x21, x8, x9

/* FFileManager::Init path (slot +0x00 of vtable 0x23dab98). */
PROBE3 init_vcall_761914_asm, init_vcall_probe, x26, x19, x24, 0x761914
PROBE  init_entry_16b3c40_asm, init_entry_probe, x26, 0x16b3c40
PROBE  fn_entry_7610a0_asm,    fn_entry_probe,   x26, 0x7610a0
PROBEQ wait_163fdb0_asm,   wait_probe_163fdb0,  x26, 0x163fdb0
PROBEQ wait_1637540_asm,   wait_probe_1637540,  x26, 0x1637540
PROBE  cmd_push_asm,       cmd_push_probe,       x15, 0x162fad8
PROBE  cmd_exec_asm,       cmd_exec_probe,       x26, 0x165bc10
PROBE  chain_asm,          chain_probe,          x20, 0x1aede7f
PROBE  spin_yield_asm,     spin_yield_probe,     x26, 0x6a29b8
