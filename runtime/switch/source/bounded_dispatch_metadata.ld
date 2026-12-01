SECTIONS {
 .lift_bounded_tail_v2 : ALIGN(8) {
 __lift_bounded_tail_v2_begin = .;
 KEEP(*(SORT_BY_NAME(lift_bounded_v2_tail.*)))
 __lift_bounded_tail_v2_end = .;
 }
 .lift_bounded_native_v2 : ALIGN(8) {
 __lift_bounded_native_v2_begin = .;
 KEEP(*(SORT_BY_NAME(lift_bounded_v2_native.*)))
 __lift_bounded_native_v2_end = .;
 }
} INSERT AFTER .rodata;
