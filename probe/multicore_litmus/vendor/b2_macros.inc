#ifdef LIFT_INDIRECT_CACHE
    .bss
    .balign 16
    .global recomp_indirect_cache
    .hidden recomp_indirect_cache
    .type recomp_indirect_cache, %object
recomp_indirect_cache:
    // 4096 x 32: key, target, sequence, reserved. No per-thread TLS allocation.
    // Odd sequence owns the writer; readers accept only identical even versions.
    .zero 131072
    .size recomp_indirect_cache, .-recomp_indirect_cache
#ifdef LIFT_INDIRECT_STATS
    .balign 8
    .global recomp_indirect_hits
    .hidden recomp_indirect_hits
recomp_indirect_hits:
    .xword 0
#endif
    .text
    .hidden lift_quota_left
    .macro CACHE_FAST slow
#if !defined(LIFT_SHEPARD_TRACE) && !defined(LIFT_INDIRECT_DIAGNOSTIC)
    stp x1,x2,[sp,#-32]!
    stp x3,x17,[sp,#16]
    adrp x1,lift_fast_diag_block
    add x1,x1,:lo12:lift_fast_diag_block
    ldar w2,[x1]
    cbnz w2,.Lcache_miss\@
    adrp x1,recomp_sample_enabled
    add x1,x1,:lo12:recomp_sample_enabled
    ldar w2,[x1]
    cbnz w2,.Lcache_miss\@
    eor x17,x0,x0,lsr #12
    and x17,x17,#4095
    adrp x1,recomp_indirect_cache
    add x1,x1,:lo12:recomp_indirect_cache
    add x17,x1,x17,lsl #5
    add x1,x17,#16
    ldar x2,[x1]
    tbnz x2,#0,.Lcache_miss\@
    ldr x3,[x17]
    eor x3,x3,x0
    cbnz x3,.Lcache_miss\@
    ldr x16,[x17,#8]
    dmb ishld
    ldr x3,[x1]
    eor x3,x3,x2
    cbnz x3,.Lcache_miss\@
    cbz x16,.Lcache_miss\@
    /* lift_quota_left is thread-local (lift_thread_state.h): same local-exec access as
     * lift_spin_yield.S; Switch reads the thread pointer from TLS+0x1f8, never TPIDR_EL0. */
#ifdef __SWITCH__
    mrs x1,tpidrro_el0
    ldr x1,[x1,#504]
#else
    mrs x1,tpidr_el0
#endif
    add x1,x1,#:tprel_hi12:lift_quota_left
    add x1,x1,#:tprel_lo12_nc:lift_quota_left
    ldr w2,[x1]
    cbz w2,.Lcache_miss\@
    sub w2,w2,#1
    cbz w2,.Lcache_miss\@
    str w2,[x1]
#ifdef LIFT_INDIRECT_STATS
    adrp x1,recomp_indirect_hits
    add x1,x1,:lo12:recomp_indirect_hits
1:  ldxr x2,[x1]
    add x2,x2,#1
    stxr w3,x2,[x1]
    cbnz w3,1b
#endif
    ldp x3,x17,[sp,#16]
    ldp x1,x2,[sp],#32
    br x16
.Lcache_miss\@:
    ldp x3,x17,[sp,#16]
    ldp x1,x2,[sp],#32
#endif
    .endm
    .macro CACHE_STORE
    cbz x16,.Lcache_skip_store\@
    ldr x3,[sp,#16]
    eor x5,x3,x3,lsr #12
    and x5,x5,#4095
    adrp x4,recomp_indirect_cache
    add x4,x4,:lo12:recomp_indirect_cache
    add x4,x4,x5,lsl #5
    add x5,x4,#16
    // Bounded try-lock: contention only skips a cache fill, never guest execution.
    ldaxr x6,[x5]
    tbnz x6,#0,.Lcache_busy\@
    // Saturate instead of wrapping: eliminates sequence ABA even in principle.
    cmn x6,#2
    b.eq .Lcache_busy\@
    add x7,x6,#1
    stxr w1,x7,[x5]
    cbnz w1,.Lcache_skip_store\@
    // Publish odd before either payload store can become visible.
    dmb ish
    str x3,[x4]
    str x16,[x4,#8]
    add x6,x6,#2
    stlr x6,[x5]
    b .Lcache_skip_store\@
.Lcache_busy\@:
    clrex
.Lcache_skip_store\@:
    .endm
#else
    .text
    .macro CACHE_FAST slow
    .endm
    .macro CACHE_STORE
    .endm
#endif
