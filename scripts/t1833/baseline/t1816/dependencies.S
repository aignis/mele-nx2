.text
.macro TRAP name
.global \name
\name:
 mov x0,#2
 adr x1,1f
 mov x2,#(2f-1f)
 mov x8,#64
 svc #0
 b abort
1: .asciz "TRAP \name\n"
2: .p2align 2
.endm
.macro ZERO name
.global \name
\name: mov x0,#0
ret
.endm
ZERO lift_equeue_dispatch
ZERO lift_videoout_dispatch
ZERO me1_math_dispatch_frame
ZERO me1_gnm_dispatch
ZERO me1_threads_current_guest_fn
TRAP lift_terminal_indirect
TRAP call_guest_cb
TRAP lift_stub_common
TRAP lift_savedata_hle
TRAP me1_heapwatch_memcpy
TRAP me1_io_hle
TRAP me1_key_create
TRAP me1_key_get
TRAP me1_key_set
TRAP me1_log
TRAP me1_memcpy_note
TRAP me1_puts
TRAP me1_sema_create
TRAP me1_sema_delete
TRAP me1_sema_signal
TRAP me1_sema_wait
TRAP me1_thread_create
TRAP me1_thread_detach
TRAP me1_thread_exit
TRAP me1_thread_join
TRAP me1_yield
TRAP nro_sh_call
TRAP recomp_lookup_guest
.data
.global me1_trace_budget
me1_trace_budget: .word 0
.global filelist_start,filelist_end,toc_blob_start,toc_blob_end
filelist_start:
filelist_end:
toc_blob_start:
toc_blob_end: .byte 0
