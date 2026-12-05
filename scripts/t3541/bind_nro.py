"""Bind the audited executable ELF segment to the final NRO payload."""
from pathlib import Path
import struct,hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3540';O=R/'out/t3541'
sha=lambda b:hashlib.sha256(b).hexdigest()
n=(C/'T3540-F1-EXPERIMENTAL-ME1.nro').read_bytes();e=(C/'switch-nx2.elf').read_bytes()
assert sha(n)=='72ab7bc2b4d4d5110a4f9b83e5f15b4cd03c407eaa3dd5702219100014323883'
assert sha(e)=='493eb209a4c5fb514f5941b3494d41f5987ed7d47e4b9054eb1d17bde57a2604'
phoff=struct.unpack_from('<Q',e,32)[0];psz,pn=struct.unpack_from('<HH',e,54);off,size=struct.unpack_from('<II',n,32);assert off==0
ph=[struct.unpack_from('<IIQQQQQQ',e,phoff+i*psz)for i in range(pn)];ex=[p for p in ph if p[0]==1 and p[1]&1];assert len(ex)==1
p=ex[0];assert p[3]==0 and p[5]<=size
assert n[0x80:p[5]]==e[p[2]+0x80:p[2]+p[5]]
r=dict(status='PASS_ELF_NRO_EXECUTABLE_PAYLOAD_IDENTITY',nro_sha256=sha(n),elf_sha256=sha(e),compared_bytes=p[5]-0x80,excluded='First 128 bytes are NRO/header metadata; trailing NRO alignment padding excluded.')
(O/'nro-binding.json').write_text(json.dumps(r,indent=2));print(r['status'],r['compared_bytes'])
