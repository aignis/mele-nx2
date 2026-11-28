"""Offline symbol check using saved PCs; no principal-thread attribution."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
import analyze_host_sample as m
p=argparse.ArgumentParser()
p.add_argument("--elf",type=Path,required=True)
a=p.parse_args()
digest="534003dddb1053c09313bcc91090dbb9f82250fb6d63fa1f1617af382ac42e07"
if m.sha256(a.elf)!=digest: raise SystemExit("historical ELF mismatch")
resolver=m.Resolver(a.elf)
expected=["service_lock.part.0","__lll_lock_wait","__libc_open"]
pcs=[]
for line in Path(__file__).with_name("historical.log").read_text().splitlines():
    if "HOST_SAMPLE " in line:
        pcs.append(int(dict(m.FIELDS.findall(line))["host_pc"],0))
resolved=[resolver.resolve(pc) for pc in pcs]
if resolved!=expected: raise SystemExit("historical resolution mismatch")
# Relocating these coordinates tests bias arithmetic, not this run's actual mapping.
bias=0x100000000
if [resolver.resolve((pc+bias)-bias) for pc in pcs]!=expected:
    raise SystemExit("relocation mismatch")
print(json.dumps(dict(elf_sha256=digest,elf_coordinates=list(map(hex,pcs)),
                     functions=resolved,principal_attribution=False,
                     actual_runtime_bias_verified=False,
                     note="Coordinate-level regression only; historic samples lack TID."),indent=2))
