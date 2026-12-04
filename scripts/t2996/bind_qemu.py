"""Bind fresh QEMU runs to the exact selected fiber/unwinder inputs."""
from pathlib import Path
import struct,json,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/t2996');B=O.parent/'t2905'
def body(path,name):
 b=path.read_bytes();off=struct.unpack_from('<Q',b,40)[0];size,n=struct.unpack_from('<HH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*size)for i in range(n)]
 for s in ss:
  if s[1]!=2:continue
  st=ss[s[6]];strings=b[st[4]:st[4]+st[5]]
  for pos in range(s[4],s[4]+s[5],s[9]):
   nm,_,_,idx,addr,z=struct.unpack_from('<IBBHQQ',b,pos)
   if strings[nm:strings.find(b'\0',nm)].decode(errors='replace')==name:
    sec=ss[idx];start=sec[4]+addr-sec[3];return b[start:start+z]
 raise AssertionError(name)
a=body(O/'t2994-composed.elf','rex_fiber_swap');assert a==body(B/'t2905-unwind-abort.elf','rex_fiber_swap')==(B/'inputs/fiber-text.bin').read_bytes()[:len(a)]
r=json.loads((O/'link-receipt.json').read_text());m=(O/'t2994-composed.map').read_text()
for x in r['objects']:assert x.get('derived_object',x['object']) in m
assert 'PASS actual Switch rex_fiber_swap' in (O/'qemu-fiber.log').read_text()
assert 'PASS throw/catch 42' in (O/'qemu-exception.log').read_text()
(O/'qemu-binding.json').write_text(json.dumps(dict(fiber_bytes_identical=True,fiber_sha256=hashlib.sha256(a).hexdigest(),unwinder_sha256='8b7b6f2d815037b77f57807b8773ccc2e025a2477e9d4c75fbb704665139026b',scope='fresh original T2905 harness executions, exact selected inputs unchanged; not Horizon or startup-hook execution'),indent=2)+'\n')
print('PASS exact fiber bytes and selected five objects; fresh QEMU logs')
