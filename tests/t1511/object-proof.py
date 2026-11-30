from pathlib import Path
import struct,subprocess,json,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/127-cpu-jumptables/t1511');B=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus')
def elf(p):
 b=p.read_bytes();off=struct.unpack_from('<Q',b,40)[0];sz,n=struct.unpack_from('<HH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*sz) for i in range(n)];symbols={}
 for s in ss:
  if s[1]!=2:continue
  t=ss[s[6]];st=b[t[4]:t[4]+t[5]]
  for i in range(s[4],s[4]+s[5],s[9]):
   no,info,other,idx,v,size=struct.unpack_from('<IBBHQQ',b,i)
   if no and idx and idx<len(ss):
    name=st[no:st.index(0,no)].decode()
    if name.startswith('_fn_'):symbols[name]=(v,idx)
 vals=sorted((v,k,idx) for k,(v,idx) in symbols.items());res={}
 for j,(v,k,idx) in enumerate(vals):
  end=vals[j+1][0] if j+1<len(vals) and vals[j+1][2]==idx else ss[idx][5]
  res[k]=b[ss[idx][4]+v:ss[idx][4]+end]
 return res
old,new=elf(B/'code_008.o'),elf(O/'code_008.o');assert old.keys()==new.keys();changed=[k for k in old if old[k]!=new[k]];assert changed==['_fn_0x7b330'],changed
(O/'function-code-proof.json').write_text(json.dumps(dict(functions=len(old),changed=changed,unchanged=len(old)-1,method='Compare exact ELF .text bytes between consecutive global guest function symbols, including profiler and padding, against the 125 object.'),indent=2));print('unchanged function code',len(old)-1)
