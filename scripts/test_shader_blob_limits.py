"""Manipulate inner allocation counts with a valid outer package SHA-256."""
from pathlib import Path
import argparse,hashlib,struct,subprocess
p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--replay',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
b=a.package.read_bytes();pos=72
u=lambda data,off:struct.unpack_from('<I',data,off)[0]
n=u(b,pos);pos+=4+n
n=u(b,pos);identity=b[pos+4:pos+4+n];pos+=4+n
metadata=b[72:pos]
count=u(b,pos);pos+=4;n=u(b,pos);key=b[pos+4:pos+4+n];pos+=4+n;n=u(b,pos);blob=b[pos+4:pos+4+n]
class Layout:
 def __init__(self,data):self.b=data;self.p=0;self.targets={}
 def pod(self,name=None):
  n=u(self.b,self.p);self.p+=4;off=self.p;self.p+=n
  if name:self.targets[name]=off
  return int.from_bytes(self.b[off:off+n],'little')
 def seq(self,name):
  size=self.pod();n=self.pod(name);self.p+=size*n
 def string(self,name):n=self.pod(name);self.p+=n
 def map(self,name):
  n=self.pod(name)
  for _ in range(n):self.pod();self.pod()
l=Layout(blob);l.pod();l.pod();l.p+=len(identity)+1;l.pod();l.pod();l.pod()
for name in ('buffers','images','samplers','fmasks'):l.seq(name)
for _ in range(16):l.pod()
l.seq('image_tables')
for _ in range(4):l.pod()
l.seq('srt_program');l.pod('flatbuf_dwords')
for _ in range(3):l.pod()
n=l.pod('gs_attribute_map')
for _ in range(n):l.pod();l.pod();l.pod()
for _ in range(27):l.pod()
# StageSpecialization runtime and 128 resource bits (two u64 words).
for _ in range(4):l.pod()
l.seq('fetch_attributes')
for _ in range(3):l.pod()
for name in ('vs_attribs','spec_buffers','spec_images','spec_fmasks','spec_samplers','spec_tables'):l.seq(name)
l.pod();l.seq('gs_copy');l.seq('spirv');l.string('msl');l.string('msl_error')
n=l.pod('msl_buffer_map')
for _ in range(n):l.pod();l.seq('msl_buffer_values')
l.map('msl_textures');l.map('msl_samplers')
for _ in range(4):l.pod()
l.map('msl_arg_entries')
for _ in range(3):l.pod()
assert l.p==len(blob),(l.p,len(blob))
for name,offset in l.targets.items():
 mutated=bytearray(blob);struct.pack_into('<I',mutated,offset,0xffffffff)
 body=metadata+struct.pack('<I',1)+struct.pack('<I',len(key))+key+struct.pack('<I',len(mutated))+mutated
 path=a.out/(name+'.me1spk');path.write_bytes(b'ME1SPK02'+hashlib.sha256(body).hexdigest().encode()+body)
 result=subprocess.run([str(a.replay.resolve()),'--shader-package-verify',str(path.resolve())],capture_output=True,text=True)
 (a.out/(name+'.txt')).write_text(result.stdout+result.stderr)
 assert result.returncode!=0 and ('allocation/count limit' in result.stdout+result.stderr or name=='flatbuf_dwords' and 'excessive flattened user data' in result.stdout+result.stderr),name
 print('PASS before allocation',name,flush=True)
print('PASS manipulated inner counters, valid outer SHA256:',len(l.targets))
