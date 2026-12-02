ENTRY(_start)
SECTIONS {
 . = 131072; .text.a : { *(.text.a) }
 . = 163844; .text.b : { *(.text.b) }
}
