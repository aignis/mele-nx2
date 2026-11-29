.text
.macro save
 sub sp,sp,#800
 stp x0,x1,[sp,#0]
 stp x2,x3,[sp,#16]
 stp x4,x5,[sp,#32]
 stp x6,x7,[sp,#48]
 stp x8,x9,[sp,#64]
 stp x10,x11,[sp,#80]
 stp x12,x13,[sp,#96]
 stp x14,x15,[sp,#112]
 stp x16,x17,[sp,#128]
 stp x18,x19,[sp,#144]
 stp x20,x21,[sp,#160]
 stp x22,x23,[sp,#176]
 stp x24,x25,[sp,#192]
 stp x26,x27,[sp,#208]
 stp x28,x29,[sp,#224]
 str x30,[sp,#240]
 add x16,sp,#800
 str x16,[sp,#248]
 mrs x16,nzcv
 str x16,[sp,#256]
 mrs x16,fpcr
 str x16,[sp,#264]
 mrs x16,fpsr
 str x16,[sp,#272]
 stp q0,q1,[sp,#288]
 stp q2,q3,[sp,#320]
 stp q4,q5,[sp,#352]
 stp q6,q7,[sp,#384]
 stp q8,q9,[sp,#416]
 stp q10,q11,[sp,#448]
 stp q12,q13,[sp,#480]
 stp q14,q15,[sp,#512]
 stp q16,q17,[sp,#544]
 stp q18,q19,[sp,#576]
 stp q20,q21,[sp,#608]
 stp q22,q23,[sp,#640]
 stp q24,q25,[sp,#672]
 stp q26,q27,[sp,#704]
 stp q28,q29,[sp,#736]
 stp q30,q31,[sp,#768]
.endm
.macro restore
 ldp q0,q1,[sp,#288]
 ldp q2,q3,[sp,#320]
 ldp q4,q5,[sp,#352]
 ldp q6,q7,[sp,#384]
 ldp q8,q9,[sp,#416]
 ldp q10,q11,[sp,#448]
 ldp q12,q13,[sp,#480]
 ldp q14,q15,[sp,#512]
 ldp q16,q17,[sp,#544]
 ldp q18,q19,[sp,#576]
 ldp q20,q21,[sp,#608]
 ldp q22,q23,[sp,#640]
 ldp q24,q25,[sp,#672]
 ldp q26,q27,[sp,#704]
 ldp q28,q29,[sp,#736]
 ldp q30,q31,[sp,#768]
 ldr x16,[sp,#256]
 msr nzcv,x16
 ldr x16,[sp,#264]
 msr fpcr,x16
 ldr x16,[sp,#272]
 msr fpsr,x16
 ldp x0,x1,[sp,#0]
 ldp x2,x3,[sp,#16]
 ldp x4,x5,[sp,#32]
 ldp x6,x7,[sp,#48]
 ldp x8,x9,[sp,#64]
 ldp x10,x11,[sp,#80]
 ldp x12,x13,[sp,#96]
 ldp x14,x15,[sp,#112]
 ldp x16,x17,[sp,#128]
 ldp x18,x19,[sp,#144]
 ldp x20,x21,[sp,#160]
 ldp x22,x23,[sp,#176]
 ldp x24,x25,[sp,#192]
 ldp x26,x27,[sp,#208]
 ldp x28,x29,[sp,#224]
 ldr x30,[sp,#240]
 add sp,sp,#800
.endm
.global __wrap__fn_0x736500
.type __wrap__fn_0x736500,%function
__wrap__fn_0x736500:
 sub sp,sp,#16
 str x30,[sp]
 save
 mov x0,sp
 mov x1,#0
 bl t1018_enter
 restore
 bl t1018_body_736500
 save
 mov x0,sp
 mov x1,#0
 bl t1018_leave
 restore
 ldr x30,[sp]
 add sp,sp,#16
 ret
.size __wrap__fn_0x736500,.-__wrap__fn_0x736500
.global __wrap__fn_0x1619f30
.type __wrap__fn_0x1619f30,%function
__wrap__fn_0x1619f30:
 sub sp,sp,#16
 str x30,[sp]
 save
 mov x0,sp
 mov x1,#1
 bl t1018_enter
 restore
 bl t1018_body_1619f30
 save
 mov x0,sp
 mov x1,#1
 bl t1018_leave
 restore
 ldr x30,[sp]
 add sp,sp,#16
 ret
.size __wrap__fn_0x1619f30,.-__wrap__fn_0x1619f30
.global __wrap__recomp_call_shim
.type __wrap__recomp_call_shim,%function
__wrap__recomp_call_shim:
 sub sp,sp,#16
 str x30,[sp]
 save
 mov x0,sp
 mov x1,#2
 bl t1018_enter
 restore
 bl __real__recomp_call_shim
 save
 mov x0,sp
 mov x1,#2
 bl t1018_leave
 restore
 ldr x30,[sp]
 add sp,sp,#16
 ret
.size __wrap__recomp_call_shim,.-__wrap__recomp_call_shim
.section .note.GNU-stack,"",%progbits

.text
.global t1018_body_736500
t1018_body_736500:
 str x30,[sp,#-16]!
 b _fn_0x736500+4

.text
.global t1018_body_1619f30
t1018_body_1619f30:
 str x30,[sp,#-16]!
 b _fn_0x1619f30+4
