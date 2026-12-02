/* Host profiling stays OFF. Match the retained Switch bridge's OFF contract:
 * the call is followed by 16 bytes of event metadata, never instructions.
 * ADD (without S) preserves NZCV; all GPRs except the required LR advance,
 * SIMD/FP state and SP remain unchanged. The Switch reference is untouched. */
    .text
    .p2align 2
    .global pf_bridge
    .type pf_bridge,%function
pf_bridge:
    add x30,x30,#16
    ret
    .size pf_bridge,.-pf_bridge
    .global lift_fixed720_stub
    .type lift_fixed720_stub,%function
lift_fixed720_stub:
    ret
    .size lift_fixed720_stub,.-lift_fixed720_stub
    .section .note.GNU-stack,"",%progbits
