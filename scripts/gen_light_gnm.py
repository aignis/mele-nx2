"""Optional scalar GNM bridge; the complete bridge remains the default."""


def inject(source):
    needle = '_recomp_call_shim:\n'
    assert source.count(needle) == 1
    entry = '''#ifdef LIFT_LIGHT_GNM
    b .Lgnm_light_check
.Lgnm_light_full:
#endif
'''
    code = '''
#ifdef LIFT_LIGHT_GNM
.text
.p2align 2
.Lgnm_light_check:
    sub sp,sp,#48
    stp x16,x17,[sp]
    mrs x16,nzcv
    str x16,[sp,#16]
    adrp x16,lift_light_gnm_enabled
    ldr w16,[x16,:lo12:lift_light_gnm_enabled]
    cbz w16,.Lgnm_light_reject
    adrp x16,lift_hle_limit
    ldr w16,[x16,:lo12:lift_hle_limit]
    cbnz w16,.Lgnm_light_reject
    adrp x16,lift_fast_trace_left
    ldr w16,[x16,:lo12:lift_fast_trace_left]
    cbnz w16,.Lgnm_light_reject
    adrp x16,lift_fast_diag_block
    ldr w16,[x16,:lo12:lift_fast_diag_block]
    cbnz w16,.Lgnm_light_reject
    adrp x16,lift_fast_heap_stats_ptr
    ldr x16,[x16,:lo12:lift_fast_heap_stats_ptr]
    cbz x16,1f
    ldr w16,[x16]
    cbnz w16,.Lgnm_light_reject
1:
    adrp x16,lift_fast_plt_base
    ldr x16,[x16,:lo12:lift_fast_plt_base]
    subs x17,x1,x16
    b.lo .Lgnm_light_reject
    tst x17,#15
    b.ne .Lgnm_light_reject
    lsr x17,x17,#4
    adrp x16,lift_fast_tbl_count
    ldr x16,[x16,:lo12:lift_fast_tbl_count]
    cmp x17,x16
    b.hs .Lgnm_light_reject
    adrp x16,lift_light_gnm_tbl
    add x16,x16,:lo12:lift_light_gnm_tbl
    ldr x16,[x16,x17,lsl #3]
    cbz x16,.Lgnm_light_reject
    str x16,[sp,#24]
    ldr x16,[sp,#16]
    msr nzcv,x16
    ldp x16,x17,[sp]
    HLE_SAVE scalar=1
    bl lift_hle_try_enter_scalar
    cbz w0,.Lgnm_light_denied
    ldr x0,[sp,#HLE_BRIDGE_SIZE+24]
    mov x1,sp
    add x2,sp,#HLE_CALL_RET
    bl me1_gnm_packet_dispatch
    str x0,[sp,#856]
    bl lift_hle_leave_scalar
    ldr x0,[sp,#856]
    cbz x0,.Lgnm_light_denied
    HLE_RETURN scalar=1
.Lgnm_light_denied:
    HLE_RETURN scalar=1,consume=0
    b .Lgnm_light_full
.Lgnm_light_reject:
    ldr x16,[sp,#16]
    msr nzcv,x16
    ldp x16,x17,[sp]
    add sp,sp,#48
    b .Lgnm_light_full
#endif
'''
    return source.replace(needle, needle + entry) + code
