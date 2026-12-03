"""T2399 structural ELF/raw ISA inspection reused unchanged."""
from pathlib import Path
import struct,collections
def inspect(path):
 b=Path(path).read_bytes();assert b[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH',b,16)==(1,183)
 off=struct.unpack_from('<Q',b,40)[0];size,n,ni=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*size) for i in range(n)];st=ss[ni];names=b[st[4]:st[4]+st[5]]
 def name(s):return names[s[0]:names.index(0,s[0])].decode()
 executable=[];hits=[];types=collections.Counter();relocations=0
 for s in ss:
  if s[2]&4:
   assert s[5]%4==0;executable.append(dict(section=name(s),bytes=s[5],words=s[5]//4))
   for i,(word,) in enumerate(struct.iter_unpack('<I',b[s[4]:s[4]+s[5]])):
    if (word&0xffffffe0)==0x04e0e3e0 or word in (0xd503447f,0xd503467f,0x04305a10) or (word&0xfffffff0)==0xe1206200 or (word&0xffffffe0) in (0xd53bd040,0xd53be040,0xd53b4240,0xd53bd0a0):hits.append(dict(section=name(s),offset=i*4,word=hex(word)))
  if s[1] in (4,9):
   assert s[1]==4 and s[9]==24 and s[5]%24==0 and s[6]<n and s[7]<n
   sym=ss[s[6]];target=ss[s[7]];assert sym[1]==2 and sym[9]==24
   for pos in range(s[4],s[4]+s[5],24):
    addr,info,addend=struct.unpack_from('<QQq',b,pos);typ=info&0xffffffff;index=info>>32
    assert addr<target[5] and index<sym[5]//24
    types[str(typ)]+=1;relocations+=1
 return dict(executable=executable,raw_executable_words=sum(x['words'] for x in executable),raw_forbidden_hits=hits,relocation_count=relocations,relocation_types=dict(types))
