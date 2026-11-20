#!/usr/bin/env python3
"""Instrument only two lifted chunks for the host Core resolver investigation."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('source', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
src = args.source.read_text(encoding='utf-8-sig')
sites = {'code_366.s': ('// 0x161ecbd: CALL [RAX+0x20]', 'core_probe_entry_asm'),
         'code_146.s': ('// 0x747dda: MOV RDI, [RIP+0x1f6c277]', 'core_probe_resolver_asm')}
selected = [] if args.source.name == 'code_407.s' else [sites[args.source.name]]
if args.source.name == 'code_407.s':
    for pc in ('18c6f05','18c6fb1','18c7060','18c70fe','18c71c6','18c7207','18c724a','18c7286'):
        selected.append((f'// 0x{pc}: CALL [RAX+0xd8]', f'core_probe_lookup_{pc}_asm'))
if args.source.name == 'code_366.s':
    selected.append(('// 0x161eee0: MOV RDI, R14', 'core_probe_iter_asm'))
for marker, target in selected:
    if src.count(marker) != 1:
        raise SystemExit(f'unexpected number of sites: {marker}')
    src = src.replace(marker, f'stp x30, xzr, [sp, #-16]!\n    bl {target}\n    ldr x30, [sp], #16\n    {marker}')
args.output.write_text(src, encoding='utf-8', newline='\n')
