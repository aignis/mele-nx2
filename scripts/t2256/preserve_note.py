"""Preserve the synthetic source's single, exact ABI2 note without touching code."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from cpu_abi import ABI_ID
def preserve(data):
 note=b'.pushsection .me1.cpuabi,"",%progbits\n.asciz "'+ABI_ID+b'"\n.popsection\n'
 if data.count(b'.me1.cpuabi')!=1 or data.count(note)!=1:raise ValueError('Expected exactly one canonical existing synthetic ABI2 note')
 if b'pf_bridge' in data or b'PF BEGIN' in data or b'_recomp_guest_context_v1' in data:raise ValueError('Profiler/ABI1 source rejected')
 return data
if __name__=='__main__':
 p,q=map(Path,sys.argv[1:]);q.write_bytes(preserve(p.read_bytes()))
