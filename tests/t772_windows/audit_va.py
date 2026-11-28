#!/usr/bin/env python3
"""Extract T800 VirtualQuery observations without inferring owners for MEM_PRIVATE."""
import argparse, hashlib, json, re
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__); p.add_argument('run',type=Path); a=p.parse_args()
f=a.run/'stderr.log'; text=f.read_text(errors='replace'); rows=[]
pattern=r'T800_VA stage=(\S+) range=\[(0x[0-9a-f]+),(0x[0-9a-f]+)\) AllocationBase=(0x[0-9a-f]+) allocation_end=(0x[0-9a-f]+) State=(0x[0-9a-f]+) Type=(0x[0-9a-f]+) Protect=(0x[0-9a-f]+) AllocationProtect=(0x[0-9a-f]+) module=(.*?) file=(.*)'
keys=['stage','base','end','AllocationBase','allocation_end','State','Type','Protect','AllocationProtect','module','file']
for m in re.finditer(pattern,text): rows.append(dict(zip(keys,m.groups())))
assert rows,'No VirtualQuery observations'
entry=[r for r in rows if r['stage']=='main_entry_before_reservation']
result={'stderr_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'observations':rows,
 'file_backed_before_reservation':[r for r in entry if r['file']],
 'private_owners_unresolved':[r for r in entry if r['Type']=='0x20000'],
 'limits':['MEM_PRIVATE has no module/file attribution; absence of a HeapWalk match does not identify its allocator.',
 'T800_VA_ONLY exits before MemoryManager and Vulkan; exit zero is diagnostic completion, not render acceptance.',
 'One instrumented NVIDIA replay failed mapping before draw. No DeviceLost observed.']}
(a.run/'va-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'observations':len(rows),'file_backed_before_reservation':result['file_backed_before_reservation']},indent=2))
