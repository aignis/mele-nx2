from pathlib import Path
import struct

def elf_view(p):
 b=Path(p).read_bytes();off=struct.unpack_from('<Q',b,40)[0];sz,n,ni=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*sz) for i in range(n)];st=ss[ni];names=b[st[4]:st[4]+st[5]]
 def name(no):return names[no:names.index(0,no)].decode() if no else ''
 sn=[name(s[0]) for s in ss];symtabs={};symbols=[]
 for idx,s in enumerate(ss):
  if s[1]!=2:continue
  q=ss[s[6]];strings=b[q[4]:q[4]+q[5]];ts=[]
  for i in range(s[4],s[4]+s[5],s[9]):
   no,info,other,sec,value,size=struct.unpack_from('<IBBHQQ',b,i);nm=strings[no:strings.index(0,no)].decode() if no else '';section=sn[sec] if sec<len(ss) else sec
   ts.append((nm or ('SECTION:'+str(section) if info&15==3 else ''),info,other,section,value,size))
  symtabs[idx]=ts;symbols +=[s for s in ts if s[0] and not s[0].startswith(('SECTION:','$x','$d'))]
 relocs=[]
 for s in ss:
  if s[1]!=4:continue
  for i in range(s[4],s[4]+s[5],s[9]):
   at,info,addend=struct.unpack_from('<QQq',b,i);symbol=symtabs[s[6]][info>>32];relocs.append((sn[s[7]],at,info&0xffffffff,symbol,addend))
 payload={sn[i]:b[s[4]:s[4]+s[5]] for i,s in enumerate(ss) if (s[2]&2 or sn[i]=='.me1.cpuabi') and s[5] and s[1]!=8}
 return payload,sorted(relocs),sorted(symbols)
