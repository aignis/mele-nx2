from pathlib import Path
import struct,json,hashlib
root=Path('/home/icasula/e3-t5-f952-20261123');out=root/'capture';out.mkdir(exist_ok=False)
cap=Path('/mnt/v/masseffect/me1-sw2/out/jobdump/run-20261121-menu2/flip_2268.me1cap')
qemu=cap.parent/'qemu.log';sfo=Path('/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/sce_sys/param.sfo')
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8<<20),b''):h.update(b)
 return h.hexdigest()
with cap.open('rb') as f:
 head=f.read(24);m0,m1,version,ns,nr,res=struct.unpack('<6I',head)
 assert (m0,m1,version,res)==(0x4631454d,0x454d4152,1,0)
 submits=[dict(zip(['dcb','dcb_bytes','ccb','ccb_bytes'],struct.unpack('<4Q',f.read(32)))) for _ in range(ns)]
 ranges=[]
 for _ in range(nr):
  guest,size=struct.unpack('<2Q',f.read(16));offset=f.tell();ranges.append(dict(guest=guest,size=size,file_offset=offset));f.seek(size,1)
 assert f.tell()==cap.stat().st_size
b=sfo.read_bytes();magic,ver,keyoff,dataoff,n=struct.unpack_from('<5I',b);assert magic==0x46535000
metadata={}
for i in range(n):
 key,fmt,length,maxlength,val=struct.unpack_from('<HHIII',b,20+i*16);name=b[keyoff+key:].split(b'\0',1)[0].decode();v=b[dataoff+val:dataoff+val+length]
 metadata[name]=struct.unpack('<I',v[:4])[0] if fmt==0x404 else v.rstrip(b'\0').decode(errors='replace')
(out/'manifest.json').write_text(json.dumps(dict(capture=str(cap),sha256=digest(cap),bytes=cap.stat().st_size,submits=submits,ranges=ranges,presentation=dict(source=str(qemu),source_sha256=digest(qemu),flip=2268,buffer_index=0,address=0x55c20000,width=1920,height=1080,pitch=1920,pixel_format=0x80000000,attribute_guest=0x2faf678),sfo=dict(path=str(sfo),sha256=digest(sfo),fields=metadata),sdk='pending ReadCompiledSdkVersion from original ELF; do not use former fixed FW450'),indent=2))
print(json.dumps(dict(submits=ns,ranges=nr,complete_bytes=cap.stat().st_size,sfo_system_ver=metadata.get('SYSTEM_VER'))))
