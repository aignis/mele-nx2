/* Each function receives the test address in x0; x1 is the tested base register. */
.text
.macro TEST name, instruction
.global \name
.type \name, %function
\name:
    mov x1, x0
    \instruction
    ret
.endm
TEST test_ldapr_w, "ldapr w0, [x1]"
TEST test_stlr_w, "stlr w0, [x1]"
TEST test_ldapr_x, "ldapr x0, [x1]"
TEST test_ldr_w, "ldr w0, [x1]"
TEST test_str_w, "str w0, [x1]"
TEST test_ldaddal_w, "ldaddal w0, w2, [x1]"
.global test_ldr_barrier
.type test_ldr_barrier, %function
test_ldr_barrier:
    mov x1, x0
    ldr w0, [x1]
    dmb ishld
    ret
