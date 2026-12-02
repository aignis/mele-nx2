from pathlib import Path
import struct,json,hashlib,datetime,re
R=Path('/mnt/v/masseffect/me1-sw2/out')
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
 b=p.read_bytes(); off=struct.unpack_from('<Q',b,40)[0]; z,n,si=struct.unpack_from('<HHH',b,58); ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*z) for i in range(n)]; st=ss[si]; names=b[st[4]:st[4]+st[5]]; sections={names[s[0]:names.index(0,s[0])].decode():s for s in ss}; syms={}
 for s in ss:
  if s[1]!=2:continue
  t=ss[s[6]]; text=b[t[4]:t[4]+t[5]]
  for o in range(s[4],s[4]+s[5],s[9]):
   no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,o)
   if no: syms[text[no:text.index(0,no)].decode()]=(info,other,idx,val,size)
 phoff=struct.unpack_from('<Q',b,32)[0]; psz,pn=struct.unpack_from('<HH',b,54)
 return b,sections,syms,[struct.unpack_from('<IIQQQQQQ',b,phoff+i*psz) for i in range(pn)]
def delta(a,b):
 assert len(a)==len(b)
 result=[]
 for start in range(0,len(a),4096):
  x=a[start:start+4096];y=b[start:start+4096]
  if x==y:continue
  for i in range(0,len(x),4):
   if x[i:i+4]!=y[i:i+4]:result.append((start+i,x[i:i+4].hex(),y[i:i+4].hex()))
 return result
