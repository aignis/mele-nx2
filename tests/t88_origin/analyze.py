from pathlib import Path
import struct,json,hashlib,sys
elf=Path(sys.argv[1]).read_bytes();cap=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(exist_ok=True,parents=True)
# Extracted ELF executable PH0: file offset0x4000, guest VA0. Never disassemble SELF offsets as guest PCs.
assert elf[:4]==b"\x7fELF"
ph=struct.unpack_from("<II6Q",elf,struct.unpack_from("<Q",elf,32)[0]);assert ph[:4]==(1,5,0x4000,0)
checks={0x604f71:"4c8b17",0x604f8e:"498d1c42",0x605045:"c5fa7f246b",0x605060:"0fb72cb0",0x605064:"81e5ff1f0000",0x60506d:"81cd00600000",0x605073:"66892c73"}
for a,h in checks.items():assert elf[0x4000+a:0x4000+a+len(bytes.fromhex(h))]==bytes.fromhex(h)
f=cap.open("rb");header=struct.unpack("<6I",f.read(24));f.seek(header[3]*32,1);rs=[]
for _ in range(header[4]):
 a,n=struct.unpack("<2Q",f.read(16));rs.append((a,n,f.tell()));f.seek(n,1)
def read(a,n):
 b,size,o=next(x for x in rs if x[0]<=a and a+n<=x[0]+x[1]);f.seek(o+a-b);return f.read(n)
assert struct.unpack("<II",read(0x12b00a0c,8))==(3,2)
assert struct.unpack("<Q",read(0x12b00bc0,8))[0]==0x12a73018
rows=[]
for name,base,count in [("Y",0x59fbf400,16),("U-linked-table",0x59fe31c0,4),("V-linked-table",0x59fec130,4)]:
 for block in [302,303]:
  a=base+block*count*2;words=list(struct.unpack("<"+"H"*count,read(a,count*2)))
  rows.append(dict(table=name,base=hex(base),block=block,address=hex(a),u16=words,low13=[w&8191 for w in words]))
descriptors=[]
for a in [0x6bffa68,0x6bffa88,0x6bffaa8]:descriptors.append(dict(address=hex(a),qwords=[hex(x) for x in struct.unpack("<4Q",read(a,32))]))
result=dict(schema=1,elf_sha256=hashlib.sha256(elf).hexdigest(),capture=str(cap),checked_machine_sites={hex(k):v for k,v in checks.items()},initial_metadata=rows,retained_stack_descriptors=descriptors,limits=["Stack contents are retained bytes, not proof of execution PC/frame.","Chroma table order is not yet independently mapped to U/V in CPU producer.","Candidate formula proven statically; actual call for frame2 block303 needs reserved dynamic observation."])
(out/"results.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
