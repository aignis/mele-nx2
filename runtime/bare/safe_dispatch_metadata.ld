/* Exact-address rows remain read-only and local labels stay local. */
SECTIONS {
 .lift_safe_metadata : ALIGN(8) {
  __lift_safe_rows_begin = .;
  KEEP(*(SORT_BY_NAME(lift_safe_row.*)))
  __lift_safe_rows_end = .;
 }
}
INSERT AFTER .rodata;
