/* SPDX-License-Identifier: GPL-3.0-or-later
 * Exact 16-byte guest VMOVUPS store shape from code_018 / guest PC 0x110912.
 * RBP is a non-frame index, restored per SysV. The instruction itself is in
 * the RX bank page at address 0x110912 and is dumped/disassembled by the bank.
 */
.text
.globl t37_execute_guest_store
.type t37_execute_guest_store,@function
t37_execute_guest_store:
 push %rbp
 mov %rsi,%rbp
 vmovups (%rdx),%xmm0
 mov $0x110912,%eax
 call *%rax
 vzeroupper
 pop %rbp
 ret
.size t37_execute_guest_store,.-t37_execute_guest_store
.section .note.GNU-stack,"",@progbits
