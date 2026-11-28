from pathlib import Path
import struct
def sections(p):
 b=p.read_bytes();off=struct.unpack_from('<Q',b,40)[0];size,n,names=struct.unpack_from('<HHH',b,58)
 headers=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*size) for i in range(n)]
 h=headers[names];strings=b[h[4]:h[4]+h[5]]
 return {strings[h[0]:].split(b'\0')[0].decode():b[h[4]:h[4]+h[5]] for h in headers if h[1]!=8}

def relocations(secs):
 sym=secs['.symtab'];strings=secs['.strtab'];res=[]
 for sec,b in secs.items():
  if not sec.startswith('.rela') or sec.startswith('.rela.debug'):continue
  for i in range(0,len(b),24):
   off,info,add=struct.unpack_from('<QQq',b,i);idx=info>>32
   nameoff=struct.unpack_from('<I',sym,idx*24)[0];name=strings[nameoff:strings.find(b'\0',nameoff)].decode()
   res.append((sec,off,info&0xffffffff,name,add))
 return res
