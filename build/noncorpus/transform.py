"""Explicit source transformations retained from Makefile.runtime-lift."""
import sys
from pathlib import Path

kind, source, output = sys.argv[1:]
text = Path(source).read_text(encoding='utf-8-sig')
if kind == 'dispatch':
    text = text.replace('    bl   me1_diag_block', '    bl   lift_diag_block\n    ldr  x0, [sp, #16]')
elif kind == 'guest_pointer':
    text = text.replace('extern uint8_t guest[];', 'extern uint8_t *guest;')
else:
    assert kind == 'normalize', kind
Path(output).write_text(text)
