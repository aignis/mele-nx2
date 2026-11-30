from pathlib import Path
import struct
class Elf:
 def __init__(self,p):
  self.p=Path(p);self.b=self.p.read_bytes();b=self.b;off=struct.unpack_from('<Q',b,40)[0];sz,n,si=struct.unpack_from('<HHH',b,58);self.ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*sz) for i in range(n)];st=self.ss[si];strings=b[st[4]:st[4]+st[5]];self.names=[strings[x[0]:].split(b'\0',1)[0].decode() for x in self.ss];self.sy={};self.symbols=[]
  for sec in self.ss:
   if sec[1]!=2:continue
   st=self.ss[sec[6]];strings=b[st[4]:st[4]+st[5]]
   for off in range(sec[4],sec[4]+sec[5],24):
    no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,off);name=strings[no:strings.find(b'\0',no)].decode();self.symbols.append((name,idx,val,size));self.sy[name]=val
 def at(self,a,n):
  for x in self.ss:
   if x[1]!=8 and x[3]<=a and a+n<=x[3]+x[5]:return self.b[x[4]+a-x[3]:x[4]+a-x[3]+n]
  raise ValueError((hex(a),n))
 def word(self,a):return struct.unpack('<I',self.at(a,4))[0]
def sx(v,n):return v-(1<<n) if v>>(n-1) else v
def branch(e,a):return a+(sx(e.word(a)&0x3ffffff,26)<<2)
def adrp(e,a):
 w=e.word(a);return (a&~4095)+(sx(((w>>5)&0x7ffff)*4+((w>>29)&3),21)<<12)
