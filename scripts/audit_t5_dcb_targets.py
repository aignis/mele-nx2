from pathlib import Path
import struct,json,collections
p=Path('out/jobdump/run-20261121-menu2/flip_2268.me1cap');out=Path('out/e3-t5-fullcap-png-20261123')
with p.open('rb') as f:
 h=struct.unpack('<6I',f.read(24));subs=[struct.unpack('<4Q',f.read(32)) for _ in range(h[3])];ranges=[]
 for _ in range(h[4]):
  a,n=struct.unpack('<2Q',f.read(16));ranges.append((a,n,f.tell()));f.seek(n,1)
 def read(a,n):
  for lo,size,off in ranges:
   if lo<=a and a+n<=lo+size:f.seek(off+a-lo);return f.read(n)
  raise Exception(hex(a))
 rows=[];writes=[];state={};drawops={0x24,0x25,0x27,0x2d,0x2c,0x30,0x35,0x38,0x9d}
 for a,n,_,_ in subs:
  w=struct.unpack('<'+'I'*(n//4),read(a,n));i=0
  while i<len(w):
   hd=w[i];typ=hd>>30
   if typ==2:i+=1;continue
   assert typ==3,(i,hex(hd))
   count=((hd>>16)&0x3fff)+1;op=(hd>>8)&255;data=w[i+1:i+1+count];assert len(data)==count
   if op==0x69:
    base=0xa000+(data[0]&0xffff)
    for j,v in enumerate(data[1:]):state[base+j]=v
    if base<=0xa318<base+len(data)-1:writes.append(dict(dword=i,base=hex(state[0xa318]<<8)))
   if op in drawops:rows.append(dict(dword=i,opcode=hex(op),cb_color0_base=hex(state.get(0xa318,0)<<8)))
   i+=count+1
 result=dict(packet_dwords=len(w),draws=rows,base_writes=writes,counts=dict(collections.Counter(r['cb_color0_base'] for r in rows)),limitations='Top-level PM4 state scan; no indirect buffers expanded; draw opcode set documented in script.')
 (out/'dcb-target-audit.json').write_text(json.dumps(result,indent=2));print(result['counts']);print(rows[-12:])
