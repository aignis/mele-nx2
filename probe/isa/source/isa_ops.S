/* Isolated instructions under test, assembled with clang -march=armv8.5-a. */
.text
.macro TEST name, instruction
.global \name
.type \name, %function
\name:
    \instruction
    ret
.endm
TEST test_cfinv, "cfinv"
.global test_rmif
.type test_rmif, %function
test_rmif:
    mov x2, xzr
    rmif x2, #0, #1
    ret
TEST test_setf8, "setf8 w0"
TEST test_setf16, "setf16 w0"
TEST test_axflag, "axflag"
TEST test_xaflag, "xaflag"
.global test_compare_pattern
.type test_compare_pattern, %function
test_compare_pattern:
    fmov s0, wzr
    fmov s2, wzr
    fcmp s0, s2
    cset w2, vs
    axflag
    rmif x2, #0, #1
    ret
