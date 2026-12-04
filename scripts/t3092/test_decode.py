"""Unknowns must survive plausible stale identities and truncated frames."""
import json
from pathlib import Path
import sys
from decode import decode

ranges=json.loads(Path(sys.argv[1]).read_text())['ranges']
imports={0x1000:'A',0x1010:'B'}
def row(pc,tag=0x1000):
    return dict(ip=pc,abi=2,regs={'r1':0x1010,'r29':tag},stack=bytearray(1024),dyn_size=1024)
assert decode(row(0x43643c),ranges,imports)==('B','x1')
assert decode(row(0x43653c,0x8000000000001000),ranges,imports)==('A','x29_low63')
assert decode(row(0x436628),ranges,imports)==(None,'restored_identity')
assert decode(row(0x400000),ranges,imports)==(None,'outside_verified_bridge')
s=row(0x436668);s['stack'][744:752]=(0x1010).to_bytes(8,'little')
assert decode(s,ranges,imports)==('B','stack_sp_plus')
s['dyn_size']=751
assert decode(s,ranges,imports)==(None,'stack_truncated')
s['dyn_size']=1024;s['stack']=s['stack'][:751]
assert decode(s,ranges,imports)==(None,'stack_truncated')
s=row(0x43653c,0x2000)
assert decode(s,ranges,imports)==(None,'unmapped_site')
s['abi']=0
assert decode(s,ranges,imports)==(None,'missing_register_abi')
print('PASS_UNKNOWN_CONSERVATION 9')
