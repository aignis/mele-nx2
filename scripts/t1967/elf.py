"""Minimal strict ELF64 LE AArch64 reader for symbols, sections and RELA."""
from pathlib import Path
import struct
class Elf:
 def __init__(self,path):
  self.data=Path(path).read_bytes();b=self.data
  assert b[:6]==b'\x7fELF\x02\x01'
  h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);assert h[2]==183
  self.shstr=h[13];self.type=h[1];self.sections=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])];self.tables={}
  for i,s in enumerate(self.sections):
   if s[1] not in (2,11):continue
   strings=self.payload(self.sections[s[6]]);a=[]
   for off in range(s[4],s[4]+s[5],s[9]):
    n,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,off)
    name=strings[n:strings.index(0,n)].decode() if n else ''
    a.append(dict(name=name,info=info,idx=idx,value=val,size=size))
   self.tables[i]=a
 def payload(self,s):return self.data[s[4]:s[4]+s[5]]
 def secname(self,i):
  b=self.payload(self.sections[self.shstr]);n=self.sections[i][0];return b[n:b.index(0,n)].decode()
 def symbols(self):return next(v for k,v in self.tables.items() if self.sections[k][1]==2)
 def refs(self,name):
  hits=[]
  for s in self.sections:
   if s[1] not in (4,9):continue
   table=self.tables[s[6]]
   for off in range(s[4],s[4]+s[5],s[9]):
    addr,info=struct.unpack_from('<QQ',self.data,off)
    if table[info>>32]['name']==name:hits.append(dict(section=s[7],offset=addr,type=info&0xffffffff))
  return hits
