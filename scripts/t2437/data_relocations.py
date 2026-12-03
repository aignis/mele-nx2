"""Validate every executable relocation in the 93 objects against final resolved bytes."""
from pathlib import Path
import sys,json,struct,collections
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
from common import configuration
c=configuration();R=Path(c['root']);O=Path(c['elf']).parent;E=Path(c['output'])
b,secs,final,ph=read(Path(c['elf']))
def at(addr,n):
 for p in ph:
  if p[0]==1 and p[3]<=addr and addr+n<=p[3]+p[5]:return b[p[2]+addr-p[3]:p[2]+addr-p[3]+n]
 raise AssertionError(hex(addr))
def sign(x,bits):return x-(1<<bits) if x&(1<<(bits-1)) else x
map_lines=Path(c['map']).read_text().split('Linker script and memory map',1)[1].splitlines()
map_bases={};section=''
import re
for line in map_lines:
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',line)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',line)
 if m:map_bases.setdefault(m[3],{})[section]=int(m[1],16)
bindings=json.loads((E/'changed-input-binding.json').read_text());counts=collections.Counter();errors=[];veneers=0
for row in bindings:
 p=Path(row['path']);raw,_,_,_=read(p);shoff=struct.unpack_from('<Q',raw,40)[0];z,n,si=struct.unpack_from('<HHH',raw,58);ss=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+i*z) for i in range(n)];names=raw[ss[si][4]:ss[si][4]+ss[si][5]]
 def name(s):return names[s[0]:names.index(0,s[0])].decode()
 bases={x['section']:int(x['address'],16) for x in row['linked_spans']}
 # T2431 TLS relocation kinds remain unsupported until explicitly reviewed.
 # Map nonexecuting sections needed by ADRP/ADD relocations as well.
 bases.update(map_bases.get(str(p),{}))
 for rel in ss:
  if rel[1]!=4 or (ss[rel[7]][2]&4 or not ss[rel[7]][2]&2):continue
  target=ss[rel[7]];tn=name(target)
  if tn not in bases:continue
  symtab=ss[rel[6]];strings=ss[symtab[6]];strings=raw[strings[4]:strings[4]+strings[5]]
  for off in range(rel[4],rel[4]+rel[5],rel[9]):
   offset,info,addend=struct.unpack_from('<QQq',raw,off);typ=info&0xffffffff;sn=info>>32
   if typ in (549,551):
    proof=json.loads((E/'dispatch-tls.json').read_text());assert proof['elf_sha256']==__import__('hashlib').sha256(b).hexdigest() and proof['dispatch_sha256']==row['sha256']
    assert bases[tn]+offset==int(proof['lookup'],16)+(0x1c if typ==549 else 0x20);counts[typ]+=1;continue
   no,st,oth,idx,value,size=struct.unpack_from('<IBBHQQ',raw,symtab[4]+sn*symtab[9]);nm=strings[no:strings.index(0,no)].decode() if no else ''
   if idx!=0 and idx<len(ss) and name(ss[idx]) in bases:S=bases[name(ss[idx])]+value
   elif nm in final:S=final[nm][3]
   else:errors.append(dict(object=p.name,type=typ,symbol=nm,reason='unresolved symbol'));continue
   addr=bases[tn]+offset;word=struct.unpack('<I',at(addr,4))[0];dest=S+addend;valid=False
   if typ in (282,283):
    actual=addr+sign(word&0x3ffffff,26)*4
    valid=(word&0xfc000000)==(0x94000000 if typ==283 else 0x14000000)
    if actual!=dest:
     # GNU AArch64 linker veneer: ADRP x16; ADD x16,x16,#lo12; BR x16.
     ins=struct.unpack('<III',at(actual,12));adrp,add,br=ins
     page=(actual&~4095)+(sign(((adrp>>29)&3)|(((adrp>>5)&0x7ffff)<<2),21)<<12)
     resolved=page+((add>>10)&4095)
     valid=valid and adrp&0x9f00001f==0x90000010 and add&0xffc003ff==0x91000210 and br==0xd61f0200 and resolved==dest
     veneers+=int(valid)
   elif typ==275:
    actual=(addr&~4095)+(sign(((word>>29)&3)|(((word>>5)&0x7ffff)<<2),21)<<12);valid=word&0x9f000000==0x90000000 and actual==dest&~4095
   elif typ==277:valid=word&0xffc00000==0x91000000 and (word>>10)&4095==dest&4095
   elif typ==257:valid=struct.unpack('<Q',at(addr,8))[0]==dest
   elif typ==261:
    if tn=='.eh_frame':
     # GNU ld shares/removes the input CIE and trims FDE alignment padding.
     # Bind the retained FDE semantically, not by pre-relaxation input offset.
     assert p.name=='switch-dispatch_gen.o'
     cie_size=struct.unpack_from('<I',raw,target[4])[0]+4
     assert struct.unpack_from('<I',raw,target[4]+4)[0]==0 and offset==cie_size+8
     base=bases[tn];fde_size=struct.unpack('<I',at(base,4))[0]+4
     cie_addr=base+4-struct.unpack('<I',at(base+4,4))[0]
     assert at(cie_addr,cie_size)==raw[target[4]:target[4]+cie_size]
     original_tail=raw[target[4]+offset+4:target[4]+target[5]].rstrip(b'\0')
     assert at(base+12,fde_size-12).rstrip(b'\0')==original_tail
     addr=base+8
    valid=struct.unpack('<i',at(addr,4))[0]==dest-addr
   if not valid:errors.append(dict(object=p.name,type=typ,symbol=nm,address=hex(addr),word=hex(word),expected=hex(dest),actual=hex(actual) if typ in (282,283,275) else None))
   counts[typ]+=1
summary=dict(status='PASS' if not errors else 'BLOCKED',relocations=sum(counts.values()),types=dict(counts),resolved_veneers=veneers,errors=errors[:30],error_count=len(errors),scope='Every retained allocated non-executable relocation of changed inputs, using final symbol/map addresses and linked bytes; no repeated ISA object scan')
(E/'resolved-data-relocations.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary)[:4000]);assert not errors
