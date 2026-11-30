import subprocess
"""Read ELF64 directly: no package dependency, verify every effective row."""
from pathlib import Path
import struct,re,json,hashlib
R=Path(__file__).resolve().parents[3];O=R/'out/t1086/exact84';W=Path('/mnt/v/masseffect/me1-sw2/out/t1086/exact84')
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
m=json.loads((O/'build.json').read_text());a=Elf(O/'control-switch.o');b=Elf(O/'candidate-switch.o');e=Elf(m['reference84_elf'])
rows=re.findall(r'\{ 0x([0-9a-f]+)ull, \(void \(\*\)\(void\)\)(\w+) \}',(O/'control.c').read_text());assert len(rows)==75320
for (addr,sym),(guest,host) in zip(rows,struct.iter_unpack('<QQ',e.symbol('recomp_dispatch_rows'))):assert guest==int(addr,16) and host==e.symbols[sym][4]
for n in ['recomp_dispatch_rows','recomp_dispatch_count','recomp_lookup_calls','recomp_sample_enabled']:assert a.symbol(n)==b.symbol(n)
def rels(obj):
 text=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-r',str(obj)],text=True)
 return text[text.index('RELOCATION RECORDS FOR [.data.rel.ro]'):text.index('RELOCATION RECORDS FOR [.debug')]
assert rels(O/'control-switch.o')==rels(O/'candidate-switch.o')
exports=lambda x:{n:(s[1],s[5] if (s[1]&15)!=2 else None) for n,s in x.symbols.items() if s[1]>>4==1}
assert exports(a)==exports(b)
size=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-size','-A',str(O/'control-switch.o'),str(O/'candidate-switch.o')],text=True)
(W/'sizes.txt').write_text(size)
(W/'audit.json').write_text(json.dumps(dict(status='PASS',effective_rows=len(rows),all84_targets=True,exports_identical=True,target_relocations_identical=True,counter_unchanged=True,hash_bytes=m['hash_bytes']),indent=2));print('AUDIT PASS',len(rows),m['hash_bytes'])

import sys;sys.path.insert(0,str(R/'tools'));from dispatch_hash import index,ROW
slots,probes=index([int(x[1],16) for x in ROW.finditer((O/'control.c').read_text())])
(W/'hash-cost.json').write_text(json.dumps(dict(entries=len(probes),slots=len(slots),load=len(probes)/len(slots),bytes=len(slots)*4,max_success_probes=max(probes),mean_success_probes=sum(probes)/len(probes),lookup_code_bytes_control=320,lookup_code_bytes_candidate=216),indent=2))
