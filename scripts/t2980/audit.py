"""Bind extracted corpus prefix to F4 executable, allowing only BL relocation."""
from pathlib import Path
import struct,json,hashlib,argparse
p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();O=a.out;R=O.parents[1];r=json.loads((O/'receipt.json').read_text());count=sum(bool(l.strip())and not l.strip().startswith(('.', '//'))and not l.strip().endswith(':') for l in r['prefix_assembly'].splitlines())
def bytes_at(p):
 b=p.read_bytes();off=struct.unpack_from('<Q',b,40)[0];z,n=struct.unpack_from('<HH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*z)for i in range(n)]
 for s in ss:
  if s[1]!=2:continue
  st=ss[s[6]];strings=b[st[4]:st[4]+st[5]]
  for pos in range(s[4],s[4]+s[5],s[9]):
   nm,_,_,idx,addr,_=struct.unpack_from('<IBBHQQ',b,pos)
   if strings[nm:strings.find(b'\0',nm)]==b'_fn_0x80':
    sec=ss[idx];start=sec[4]+addr-sec[3];return b[start:start+4*count]
 raise AssertionError('symbol missing')
x=bytes_at(R/'t2592-thor-01/thor.elf');y=bytes_at(O/'instruction.elf');branches=[]
for i in range(count):
 before,after=struct.unpack_from('<I',x,4*i)[0],struct.unpack_from('<I',y,4*i)[0]
 if before>>26==0b100101:assert after>>26==0b100101;branches.append(i)
 else:assert before==after,(i,hex(before),hex(after))
assert len(branches)==4
print('PASS',count,'corpus instructions; BL relocations only:',branches)
