ENTRY(_start)
SECTIONS {
 . = 98304; .text.b : { *(.text.b) }
 . = 131072; .text.a : { *(.text.a) }
}
