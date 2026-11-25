
from pathlib import Path
import struct,json,hashlib,sys
repo=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
asset=Path('/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/BioGame/Movies/GLO_Relay_LOAD.bik')
bink=asset.read_bytes();asset_sha=hashlib.sha256(bink).hexdigest();assert asset_sha=='a7e926d4a61f9be603ae325fd5dc565c8ff0bc229f2c3cf78bc81e54c7e3821b'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
class Capture:
 def __init__(self,path):
  self.path=path;self.f=path.open('rb');header=struct.unpack('<6I',self.f.read(24));assert header[:3]==(0x4631454d,0x454d4152,1)
  self.submits=[struct.unpack('<4Q',self.f.read(32)) for _ in range(header[3])];self.ranges=[]
  for _ in range(header[4]):
   a,n=struct.unpack('<2Q',self.f.read(16));self.ranges.append((a,n,self.f.tell()));self.f.seek(n,1)
  assert self.f.tell()==path.stat().st_size
 def read(self,a,n):
  low,size,off=next(x for x in self.ranges if x[0]<=a and a+n<=x[0]+x[1]);self.f.seek(off+a-low);return self.f.read(n)
 def q(self,a):return struct.unpack('<Q',self.read(a,8))[0]
def draws(c):
 regs={};out=[]
 for a,size,_,_ in c.submits:
  words=struct.unpack('<'+str(size//4)+'I',c.read(a,size));i=0
  while i<len(words):
   h=words[i]
   if h>>30==2:i+=1;continue
   assert h>>30==3
   n=((h>>16)&16383)+1;op=(h>>8)&255;body=words[i+1:i+1+n]
   if op==0x76:
    for k,v in enumerate(body[1:]):regs[(body[0]&65535)+k]=v
   if op==0x2d:
    srt=regs[0x18]|regs[0x19]<<32
    y=regs[0xc]<<8;uv=struct.unpack('<I',c.read(srt,4))[0]<<8
    out.append(dict(dcb_dword=i,ps=hex(regs[8]<<8),Y=hex(y),UV=hex(uv),pixel_srt=hex(srt)))
   i+=n+1
 return out
records=[]
for n in range(1,5):
 path=Path('/home/icasula/e3-t8b-dirty-scanner-v10-20261124/bink-caps')/('flip_%03d.me1cap'%n)
 original=Path('/mnt/v/masseffect/me1-sw2/out/jobdump/run-20261122-movie')/path.name
 digest=sha(path);assert digest==sha(original)
 if n==1:assert digest=='72ae200eeb4966901f6dba6cc060b5ab3a58713150ba1918e644bbad0d041e90'
 c=Capture(path);instance=0x12b00a00;filebase=0x12b109f0;context=0x12a73018;owner=0x129e7e00
 assert c.read(filebase,len(bink))==bink
 assert c.q(owner+0x20)==filebase and c.q(owner+0x70)==instance
 assert c.q(instance+0x1c0)==context and c.q(context+0xf0)==instance
 width,height,total,frame,last,rate,div=struct.unpack('<7I',c.read(instance,28))
 assert (width,height,total,rate,div)==(2880,1620,399,10000000,333333)
 assert frame==last+1 and last==n+1
 pairs=[]
 for slot in range(3):
  yt=c.q(context+0x300+slot*0x40);ut=c.q(context+0x310+slot*0x40)
  pairs.append(dict(slot=slot,Y_texture=hex(yt),UV_texture=hex(ut),Y=hex(c.q(yt+0x18)),UV=hex(c.q(ut+0x18))))
 draw=draws(c);assert len(draw)==1
 assert draw[0]['Y']==pairs[last%3]['Y'] and draw[0]['UV']==pairs[last%3]['UV']
 next_offset=struct.unpack_from('<I',bink,0x3c+(frame-1)*4)[0]&~1
 assert c.q(instance+0xc0)==filebase+next_offset
 records.append(dict(capture=str(path),original=str(original),sha256=digest,flip_serial=n,source_complete_file_match=True,owner=dict(guest=hex(owner),file_pointer_field=hex(owner+0x20),bink_pointer_field=hex(owner+0x70)),file_base=hex(filebase),instance=hex(instance),public_prefix=dict(width=width,height=height,total_frames=total,FrameNum=frame,LastFrameNum=last,rate=rate,rate_div=div),gpu_context=hex(context),surfaces=pairs,draw=draw[0],next_frame_file_offset=hex(next_offset),instance_pointer_at_c0=hex(c.q(instance+0xc0)),surface_slot_used=last%3))
logpath=Path('/mnt/v/masseffect/me1-sw2/out/jobdump/run-20261122-movie/qemu.log');lines=logpath.read_text(errors='replace').splitlines()
selected=[dict(line=i+1,text=l) for i,l in enumerate(lines) if (3201<=i+1<=3227 or 3789<=i+1<=3807)]
(out/'original-log-evidence.json').write_text(json.dumps(dict(path=str(logpath),sha256=sha(logpath),lines=selected),indent=2))
result=dict(asset=dict(path=str(asset),sha256=asset_sha,bytes=len(bink),magic=bink[:4].decode(),width=2880,height=1620,total_frames=399),records=records,identified_001=dict(bink_frame_one_based=2,bink_frame_zero_based=1,pts_seconds=333333/10000000,Y='0x59906000',UV='0x59d81800',FrameNum_next=3,LastFrameNum=2,surface_ring_slot=2),limits=['No claim that capture flip serial equals Bink frame number.','Owner and GPU-context offsets are observed game-instance layout, not a universal Bink ABI.','Original VideoOut flip log target differs from replay CB target; this identifies captured draw planes, not a photographed console frame.','No reconstruction of pre-capture writer of coefficient masks; no decoder correctness claim.'],public_abi_context='https://github.com/TheSuperHackers/bink-sdk-stub/blob/master/bink.h')
(out/'identity-chain.json').write_text(json.dumps(result,indent=2))
(out/'script-identity.json').write_text(json.dumps(dict(parent='9a418f94',script_sha256=sha(Path(__file__)),method='Read-only original capture recovery; no QEMU recapture required because original instance/file/surface/draw links are present.'),indent=2))
(out/'hashes.json').write_text(json.dumps({p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='hashes.json'},indent=2))
print('T82_IDENTIFIED original001 Bink_frame=2 zero_based=1 chain_controls=002,003,004')
