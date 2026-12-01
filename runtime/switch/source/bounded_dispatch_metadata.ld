SECTIONS {
 .lift_bounded_tail : ALIGN(8) {
 __lift_bounded_tail_begin = .;
 KEEP(*(SORT_BY_NAME(lift_bounded_tail.*)))
 __lift_bounded_tail_end = .;
 }
} INSERT AFTER .rodata;
