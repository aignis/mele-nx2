ENTRY(_start)
SECTIONS {
 . = 98308; .text.b : { *(.text.b) }
 . = 131072; .text.a : { *(.text.a) }
}
