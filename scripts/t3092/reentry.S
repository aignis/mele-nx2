.text
.global reentry_a
.global reentry_b
.global phase_a_before
.global phase_b
.global phase_a_after
.p2align 2
reentry_a:
 stp x29,x30,[sp,#-32]!
 str x0,[sp,#16]
 mov x4,#1000
phase_a_before:
 subs x4,x4,#1
 b.ne phase_a_before
 mov x1,#0x1060
 mov x2,#0
 mov x3,#0
 mov x4,#0
 bl test_enter_trampoline
 // B returns -1, a valid memcmp-like result, without selecting fallback.
 cmn x0,#1
 b.ne bad_reentry
 mov x4,#1000
phase_a_after:
 subs x4,x4,#1
 b.ne phase_a_after
 adrp x0,reentry_fallback
 ldr w0,[x0,:lo12:reentry_fallback]
 cbz w0,1f
 mov x0,#-1
 b 2f
1: mov x0,#7
2: ldp x29,x30,[sp],#32
 ret
reentry_b:
 mov x4,#1000
phase_b:
 subs x4,x4,#1
 b.ne phase_b
 mov x0,#-1
 ret
bad_reentry:
 brk #0x3092
.section .note.GNU-stack,"",%progbits
