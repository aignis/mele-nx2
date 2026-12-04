"""Exclusive scalar threadid bridge; disabled unless the linked closure is certified."""
from pathlib import Path
import sys

def transform(source):
    marker = '    sub sp, sp, #608\n'
    assert source.count(marker) == 1
    gate = '''#if defined(T2825_CERTIFIED) && !defined(LIFT_CALL_DIAGNOSTICS)
    adrp x2, lift_fast_threadid
    add x2, x2, :lo12:lift_fast_threadid
    cmp x16, x2
    b.eq .Lt2825_threadid
#endif
'''
    source = source.replace(marker, gate + marker)
    marker = '.Lfast_slow:\n'
    assert source.count(marker) == 1
    leaf = '''#if defined(T2825_CERTIFIED) && !defined(LIFT_CALL_DIAGNOSTICS)
.Lt2825_threadid:
    // Same guards/table/tag semantics as the full bridge. No other wrapper enters.
    sub sp, sp, #80
    stp x8, x9, [sp]
    stp x10, x11, [sp, #16]
    stp x12, x13, [sp, #32]
    stp x14, x15, [sp, #48]
    stp x29, x30, [sp, #64]
    orr x29, x1, x17, lsl #63
    mov x0, x28
    mov x1, x24
    mov x2, x23
    mov x3, x22
    bl lift_fast_threadid
    tbz x29, #63, .Lt2825_success
    cmn x0, #1
    b.ne .Lt2825_success
    and x1, x29, #0x7fffffffffffffff
    mov x0, xzr
    ldp x29, x30, [sp, #64]
    ldp x14, x15, [sp, #48]
    ldp x12, x13, [sp, #32]
    ldp x10, x11, [sp, #16]
    ldp x8, x9, [sp]
    add sp, sp, #80
    b .Lfast_slow
.Lt2825_success:
    mov x19, x0
    ldp x29, x30, [sp, #64]
    ldp x14, x15, [sp, #48]
    ldp x12, x13, [sp, #32]
    ldp x10, x11, [sp, #16]
    ldp x8, x9, [sp]
    add sp, sp, #80
    add x26, x26, #8
    ldr x16, [sp]
    msr nzcv, x16
    add sp, sp, #16
    ret
#endif
'''
    return source.replace(marker, leaf + marker)

if __name__ == '__main__':
    src, dst = map(Path, sys.argv[1:])
    dst.write_text(transform(src.read_text()))
