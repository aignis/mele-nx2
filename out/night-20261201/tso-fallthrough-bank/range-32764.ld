ENTRY(_start)
SECTIONS {
 . = 131072; .text.a : { *(.text.a) }
 . = 163840; .text.b : { *(.text.b) }
}
