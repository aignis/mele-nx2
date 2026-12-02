"""Independent fixture and parser: PSF header/index layout from upstream psf.h.
No production codec imported. Different entry order, extra vendor field, fixed mtime.
"""
import struct
from pathlib import Path
PIXEL=bytes.fromhex('89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000b49444154789c636000020000050001a5f645400000000049454e44ae426082')
EXPECTED={'MAINTITLE':'Commander','SUBTITLE':'Normandy','DETAIL':'Static kernel path','SAVEDATA_LIST_PARAM':0x12345678,'SAVEDATA_DIRECTORY':'slot_00','TITLE_ID':'CUSA19500','SAVEDATA_BLOCKS':struct.pack('<Q',96),'ACCOUNT_ID':bytes(8)}
def encode(values):
 keys=bytearray();payload=bytearray();indices=[];count=len(values);keybase=20+count*16
 for key,v in values.items():
  k=len(keys);keys+=key.encode()+b'\0'
  if isinstance(v,str):fmt=0x0204;b=v.encode()+b'\0'
  elif isinstance(v,int):fmt=0x0404;b=struct.pack('<I',v)
  else:fmt=0x0004;b=v
  indices.append((k,fmt,b))
 database=keybase+len(keys);entries=[]
 for k,fmt,b in indices:
  while (database+len(payload))%4:payload+=b'\0'
  entries.append(struct.pack('<HHIII',k,fmt,len(b),len(b),len(payload)));payload+=b
 return struct.pack('<4sIIII',b'\0PSF',0x101,keybase,database,count)+b''.join(entries)+keys+payload

def decode(blob):
 magic,version,keys,data,count=struct.unpack_from('<4sIIII',blob);assert magic==b'\0PSF' and version in (0x100,0x101);out={}
 for i in range(count):
  k,fmt,n,cap,d=struct.unpack_from('<HHIII',blob,20+16*i);assert n<=cap and data+d+cap<=len(blob)
  key=blob[keys+k:blob.index(0,keys+k)].decode();v=blob[data+d:data+d+n]
  out[key]=v[:-1].decode() if fmt==0x0204 else struct.unpack('<I',v)[0] if fmt==0x0404 else v
 return out

def seed(root):
 p=Path(root)/'268435457/slot_00';(p/'sce_sys').mkdir(parents=True)
 (p/'save.bin').write_bytes(b'persisted across a new process')
 (p/'sce_sys/icon0.png').write_bytes(b'persisted across a new process')
 values={'VENDOR_TOKEN':0xaabbccdd,**EXPECTED};(p/'sce_sys/param.sfo').write_bytes(encode(values))

def check(root,vendor=False):
 p=Path(root)/'268435457/slot_00/sce_sys';values=decode((p/'param.sfo').read_bytes())
 for k,v in EXPECTED.items():assert values[k]==v,(k,values[k],v)
 if vendor:assert values['VENDOR_TOKEN']==0xaabbccdd
 assert (p/'icon0.png').read_bytes()==b'persisted across a new process'
