"""Tag an independently transformed source with the existing CPU ABI contract."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from cpu_abi import ABI_ID
p,q=map(Path,sys.argv[1:]);data=p.read_bytes();assert b'pf_bridge' not in data and b'PF BEGIN' not in data
assert b'_recomp_guest_context_v1' not in data, 'Unresolved ABI1 helper cannot receive an ABI2 tag'
q.write_bytes(data+b'\n.section .me1.cpuabi,"a"\n.asciz "'+ABI_ID+b'"\n')
