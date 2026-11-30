"""T1454 (enlace efectivo): final ELF branch/GOT proofs, no execution or patching."""
from pathlib import Path
import struct,json,bisect,subprocess,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/128-normandy-profile-fixed'); ELF=O/'128-normandy-profile-fixed-ME1-nx2.elf'; b=ELF.read_bytes()
shoff=struct.unpack_from('<Q',b,40)[0]; z,n=struct.unpack_from('<HH',b,58); ss=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*z) for i in range(n)]
syms={}; allrows=[]
for s in ss:
 if s[1]!=2:continue
 t=ss[s[6]];st=b[t[4]:t[4]+t[5]]
 for off in range(s[4],s[4]+s[5],s[9]):
  no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,off)
  if no and idx:
   name=st[no:st.index(0,no)].decode(); syms[name]=(val,size,info,idx);allrows.append((name,val,size,info,idx))
def data(addr,n):
 for s in ss:
  if s[1]!=8 and s[3]<=addr and addr+n<=s[3]+s[5]:return b[s[4]+addr-s[3]:s[4]+addr-s[3]+n]
 raise AssertionError(hex(addr))
def word(addr):return struct.unpack('<I',data(addr,4))[0]
def signed(x,n):return x-(1<<n) if x&(1<<(n-1)) else x
def page(pc,w):return (pc&~4095)+(signed(((w>>29)&3)|(((w>>5)&0x7ffff)<<2),21)<<12)
funcs=sorted((v,name,size) for name,v,size,info,idx in allrows if info&15==2 and size); addrs=[v for v,_,_ in funcs]
def caller(addr):
 k=bisect.bisect_right(addrs,addr)-1
 if k>=0 and addr<funcs[k][0]+funcs[k][2]:return funcs[k][1]
 return hex(addr)
entry=syms['_recomp_call_shim']; next_global=min(v for name,v,size,info,idx in allrows if idx==entry[3] and info>>4 in (1,2) and v>entry[0]); funcs.append((entry[0],'_recomp_call_shim',next_global-entry[0])); funcs.sort()
ven={v:name for name,(v,size,info,idx) in syms.items() if name.endswith('_veneer')}
def resolve(addr):
 if addr not in ven:return addr
 w1,w2,w3=struct.unpack('<III',data(addr,12))
 if w1&0x9f00001f==0x90000010 and w2&0xffc003ff==0x91000210 and w3==0xd61f0200:return page(addr,w1)+((w2>>10)&4095)
 raise AssertionError(('unrecognized veneer',ven[addr],hex(addr)))
