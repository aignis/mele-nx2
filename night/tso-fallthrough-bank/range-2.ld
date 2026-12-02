ENTRY(_start)
target = 0x20006;
SECTIONS { . = 0x20000; .text.a : { *(.text.a) } }
