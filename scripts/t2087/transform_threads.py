"""Apply only shared HLE depth/admission changes to the retained Thor adapter.

T2039's adapter already has profiler event calls removed. Preserve every byte
outside the HLE hook block; make that explicit in the compilation receipt.
"""
from pathlib import Path
import re
import sys

frozen, production, output = map(Path, sys.argv[1:])
old=frozen.read_text()
new=production.read_text()
begin='static _Thread_local unsigned g_hle_depth[THREAD_MAX + 1];'
end='void lift_quota_tick(void) {'
a,b=old.index(begin),old.index(end)
c,d=new.index(begin),new.index(end)
block=re.sub(r'pf_event\(PF_HLE_(?:IN|OUT),0,0\); ?', '', new[c:d])
assert 'pf_event(' not in block
output.write_text(old[:a]+block+old[b:])
