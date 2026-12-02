/* CPU/HLE-only platform delta: telemetry hooks are disabled. The corpus
 * call sites remain exact133. RET preserves GPR/SIMD/NZCV/FP state and SP. */
    .text
    .p2align 2
    .global pf_bridge
    .type pf_bridge,%function
pf_bridge:
    ret
    .size pf_bridge,.-pf_bridge
    .global lift_fixed720_stub
    .type lift_fixed720_stub,%function
lift_fixed720_stub:
    ret
    .size lift_fixed720_stub,.-lift_fixed720_stub
    .section .note.GNU-stack,"",%progbits
