.text
.align 2
.global __aarch64_read_tp
.type __aarch64_read_tp,%function
__aarch64_read_tp:
    mrs x0, tpidr_el0
    ret
.size __aarch64_read_tp, .-__aarch64_read_tp
