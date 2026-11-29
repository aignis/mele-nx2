"""Validate a closed capture using only its own memory; decoder must use destination478."""
from pathlib import Path
import struct,hashlib,subprocess,tempfile,os,json
class Reader:
 def __init__(self,data):self.b=data;self.i=0
 def take(self,n):
  if n>len(self.b)-self.i:raise ValueError('truncated capture')
  x=self.b[self.i:self.i+n];self.i+=n;return x
 def num(self,fmt='Q'):return struct.unpack('<'+fmt,self.take(struct.calcsize('<'+fmt)))[0]
 def blob(self):return self.take(self.num())
def validate(folder,decoder,build=None,run=None):
 folder=Path(folder);assert (folder/'complete').read_bytes()==b'1\n','incomplete'
 data=(folder/'inputs').read_bytes();meta=(folder/'meta478').read_bytes();assert len(data)<=2*1024*1024
 assert (folder/'hashes').read_text()=='T1059-v1 sha1\ninputs '+hashlib.sha1(data).hexdigest()+'\nmeta478 '+hashlib.sha1(meta).hexdigest()+'\n','hash mismatch'
 r=Reader(data);assert r.num('I')==1
 bi,ri,identity=r.blob(),r.blob(),r.blob();assert bi and ri and len(identity)==64
 if build is not None:assert bi.decode()==build,'build mismatch'
 if run is not None:assert ri.decode()==run,'run mismatch'
 ph,idx,base=r.num(),r.num(),r.num();code,ud,profile=r.blob(),r.blob(),r.blob();assert code and len(code)%4==0 and len(ud)==64
 memory={};mapping={};records=[];count=r.num();assert count<=4096
 for _ in range(count):
  at,kind,valid=r.num(),r.num('I'),r.num('?');b=r.blob();assert kind in (0,1) and at+len(b)<2**64
  for i,v in enumerate(b):
   assert mapping.setdefault(at+i,valid)==valid,'mapping conflict'
   if valid:assert memory.setdefault(at+i,v)==v,'byte conflict'
  if not valid:assert not any(b),'invalid read nonzero'
  records.append((at,kind,valid,b))
 # Writer478 can reserve trailing zeros; accept only exact reconstruction of inputs archive allocation (normally no tail here).
 assert r.i==len(data) or (r.i+1==len(data) and data[-1]==0),'unexpected tail'
 with tempfile.TemporaryDirectory() as t:
  env=os.environ|{'T985_META_STATE':str(Path(t)/'state'),'XDG_DATA_HOME':t}
  result=subprocess.run([str(decoder),'meta',str(folder/'meta478')],env=env,text=True,capture_output=True,check=True)
  state=Reader((Path(t)/'state').read_bytes());flat=list(struct.unpack('<'+'I'*(n:=state.num()),state.take(n*4)));program=list(struct.unpack('<'+'I'*(n:=state.num()),state.take(n*4)))
  decoded=json.loads(result.stdout);assert decoded['permutation_hash']==ph and decoded['permutation_index']==idx
 original=list(struct.unpack('<16I',ud));assert flat[:16]==original
 # Empty memory is reconstructed solely from validated effective returns above.
 dst=original+[0]*max(0,len(flat)-16);stack=[];cur=0;pc=0;ended=False
 def nextword():
  nonlocal pc
  assert pc<len(program);v=program[pc];pc+=1;return v
 def read(at,n):return bytes(memory.get(at+i,0) for i in range(n))
 while pc<len(program):
  op=nextword()
  if op==0:assert not stack and pc==len(program);ended=True;break
  if op==1:
   reg=nextword();assert reg+1<16;stack.append(cur);cur=(original[reg]|original[reg+1]<<32)&0xffffffffffff
  elif op==2:
   off=nextword();stack.append(cur);at=cur+off*4
   assert any(a==at and k==0 and len(b)==8 for a,k,v,b in records),'missing effective pointer read'
   cur=int.from_bytes(read(at,8),'little')&0xffffffffffff
  elif op==3:
   off,out=nextword(),nextword();assert out<len(dst);at=cur+off*4
   assert any(a==at and k==0 and len(b)==4 for a,k,v,b in records),'missing effective SRT read'
   dst[out]=int.from_bytes(read(at,4),'little')
  elif op==4:assert stack;cur=stack.pop()
  else:raise ValueError('bad SRT op')
 assert ended or not program;assert dst==flat,'SRT state differs'
 return dict(build=bi.decode(),run=ri.decode(),reads=count,memory_bytes=len(memory),code_bytes=len(code),meta=decoded,status='closed SRT from empty memory; translation/GPU not asserted')
if __name__=='__main__':
 import sys
 print(json.dumps(validate(sys.argv[1],sys.argv[2]),indent=2))
