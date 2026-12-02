/* Host-bench FIOS directory index, generated from HOST_ROOT into $(BUILD)/. */
    .section .rodata
    .globl filelist_start
    .p2align 4
filelist_start:
#ifndef FILELIST_PATH
#define FILELIST_PATH "build/filelist.txt"
#endif
    .incbin FILELIST_PATH
    .globl filelist_end
filelist_end:
