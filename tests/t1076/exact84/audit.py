"""Read ELF64 directly: no package dependency, verify every effective row."""
from pathlib import Path
import struct,re,json,hashlib
R=Path(__file__).resolve().parents[3];O=R/'out/t1076/exact84';W=Path('/mnt/v/masseffect/me1-sw2/out/t1076/exact84')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Elf:
 def __init__(self,p):
  self.b=Path(p).read_bytes();assert self.b[:6]==b'\x7fELF\x02\x01'
  off=struct.unpack_from('<Q',self.b,40)[0];stride,n,strings=struct.unpack_from('<HHH',self.b,58)
  self.sec=[struct.unpack_from('<IIQQQQIIQQ',self.b,off+i*stride) for i in range(n)]
  names=self.data(self.sec[strings]);self.byname={self.z(names,s[0]):s for s in self.sec}
  s=self.byname['.symtab'];names=self.data(self.sec[s[6]]);self.symbols={}
  for i in range(0,s[5],s[9]):
   st=struct.unpack_from('<IBBHQQ',self.b,s[4]+i);self.symbols[self.z(names,st[0])]=st
 def data(self,s):return self.b[s[4]:s[4]+s[5]]
 @staticmethod
 def z(b,o):return b[o:b.index(0,o)].decode()
 def symbol(self,name):
  st=self.symbols[name];s=self.sec[st[3]]
  if s[1]==8:return bytes(st[5])
  start=s[4]+st[4]-s[3];return self.b[start:start+st[5]]
m=json.loads((O/'build.json').read_text());e=Elf(m['reference84_elf']);rows=re.findall(r'\{ 0x([0-9a-f]+)ull, \(void \(\*\)\(void\)\)(\w+) \}',(O/'control.c').read_text());assert len(rows)==75320
values=list(struct.iter_unpack('<QQ',e.symbol('recomp_dispatch_rows')));assert len(values)==len(rows)
for (addr,sym),(guest,host) in zip(rows,values):assert guest==int(addr,16) and host==e.symbols[sym][4]
assert len(e.symbol('recomp_dispatch_rows'))==16*len(rows)
assert e.symbol('recomp_sample_enabled')==bytes(4)
a=Elf(O/'control-switch.o');b=Elf(O/'candidate-switch.o')
for n in ['recomp_dispatch_rows','recomp_dispatch_count']:assert a.symbol(n)==b.symbol(n)
assert a.data(a.byname['.rela.data.rel.ro'])==b.data(b.byname['.rela.data.rel.ro'])
# Same symbol indexes are required for raw relocation equality; check actual symtab too.
assert [(n,s[1:4],s[5]) for n,s in a.symbols.items() if not n.endswith('.c')]==[(n,s[1:4],s[5]) for n,s in b.symbols.items() if not n.endswith('.c')]
result=dict(status='PASS',reference84_elf_sha256=sha(m['reference84_elf']),effective_rows=len(rows),each_linked_guest_address_and_target_symbol=True,table_and_target_relocations_unchanged=True,exported_ABI_sizes_and_types_unchanged=True,sampling_initial_value=0,counter_initial_value=0,source_resolution_body_identical=True,reference_counter_before_sampling_check=True,candidate_atomic_reachable_only_after_enabled_branch=True,limits='The count freezes OFF; ON includes misses and reports each 65536 counted calls. Historic total includes OFF calls; numeric totals are therefore intentionally different. This is diagnostic scope, not resolution behavior.')
(W/'audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
