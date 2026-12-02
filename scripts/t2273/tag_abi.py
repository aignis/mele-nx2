"""Preserve an existing canonical ABI2 note or tag a newly transformed chunk."""
from pathlib import Path
import sys
W=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(W/'scripts/t2256'))
from preserve_note import preserve
p,q=map(Path,sys.argv[1:]);data=p.read_bytes()
if b'.me1.cpuabi' in data:q.write_bytes(preserve(data))
else:
 sys.path.insert(0,str(W/'scripts'))
 from cpu_abi import ABI_ID
 assert b'pf_bridge' not in data and b'PF BEGIN' not in data and b'_recomp_guest_context_v1' not in data
 q.write_bytes(data+b'\n.section .me1.cpuabi,"a"\n.asciz "'+ABI_ID+b'"\n')
