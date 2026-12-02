ENTRY(_start)
SECTIONS {
 . = 131072; .text.a : { *(.text.a) }
 . = 131078; .text.b : { *(.text.b) }
}
