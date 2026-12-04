"""Boundary regression for the exact linked shim (no synthetic address map)."""
from elf_ranges import derive
from pathlib import Path
import json
import sys

result, _ = derive(sys.argv[1])
ranges = result['ranges']


def at(pc):
    found = [r for r in ranges if int(r['begin'], 16) <= pc < int(r['end'], 16)]
    assert len(found) <= 1
    return found[0]['carrier'] if found else 'unknown'


# PC before and after each load of the saved caller's x29 must differ.
assert at(0x4365b4) == 'x29_low63'
assert at(0x4365b8) == 'x1'
assert at(0x436624) == 'x29_low63'
assert at(0x436628) == 'unknown'
assert at(0x43653c) == 'x29_low63'
assert at(0x436664) == 'x1'
assert at(0x436668) == 'stack_sp_plus'
assert at(0x436860) == 'stack_sp_plus'
assert at(0x436864) == 'x1'
assert at(0x43686c) == 'unknown'
assert at(0x400000) == 'unknown'
out = Path(sys.argv[2])
out.write_text(json.dumps(dict(status='PASS_ELF_PC_BOUNDARIES',
                              elf_sha256=result['elf_sha256'], checks=11,
                              scope='Carrier ranges only, not active-import validation'), indent=2)+'\n')
print('PASS_ELF_PC_BOUNDARIES 11')
