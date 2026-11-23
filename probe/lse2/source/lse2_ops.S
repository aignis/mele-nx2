/* Each instruction is isolated so BEFORE remains durable if it faults. */
.text
.arch armv8.3-a
.macro OP name, insn
.global \name
.type \name, %function
\name:
    \insn
    ret
.size \name, .-\name
.endm
OP load16, "ldaprh w0, [x0]"
OP load32, "ldapr w0, [x0]"
OP load64, "ldapr x0, [x0]"
OP store16, "stlrh w1, [x0]"
OP store32, "stlr w1, [x0]"
OP store64, "stlr x1, [x0]"
