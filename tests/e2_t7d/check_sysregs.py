#!/usr/bin/env python3
"""Conservative scan of instructions in objdump disassembly of Tier 2 units."""
import re,sys
allowed={0xD51BE020,0xD51BE000,0xD51B4200,0xD51B4400,0xD51B4420,0xD51BD040,0xD51BD060}
read_only={0xD51B0020,0xD51B00E0}
count=0
for line in open(sys.argv[1],encoding='utf8'):
    m=re.match(r'^\s*[0-9a-f]+:\s+([0-9a-f]{8})\s',line,re.I)
    if not m: continue
    word=int(m.group(1),16)
    if word & 0xfff00000 not in (0xd5300000,0xd5100000): continue
    reg=word & 0xffdfffe0
    if reg not in allowed and not (word & 0x00200000 and reg in read_only):
        print('DISALLOWED_SYSREG',line.strip());count+=1
if count: raise SystemExit(1)
print('TIER2_SYSREG_SCAN_PASS')
