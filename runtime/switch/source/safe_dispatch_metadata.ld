SECTIONS {
 .lift_safe_metadata_v2 : ALIGN(8) {
 __lift_safe_rows_v2_begin = .;
 KEEP(*(SORT_BY_NAME(lift_safe_v2_row.*)))
 __lift_safe_rows_v2_end = .;
 }
 .lift_metadata_v1_forbidden : { KEEP(*(lift_safe_row.* lift_bounded_tail.*)) }
 ASSERT(SIZEOF(.lift_metadata_v1_forbidden) == 0, "v1 metadata forbidden in PIE v2")
 PROVIDE_HIDDEN(__lift_bounded_code_begin = ADDR(.text));
 PROVIDE_HIDDEN(__lift_bounded_code_end = ADDR(.text) + SIZEOF(.text));
} INSERT AFTER .rodata;
