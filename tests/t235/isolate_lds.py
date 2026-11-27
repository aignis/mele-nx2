"""T603 op70 fixture: entry LDS seeds are diagnostic, never product shader patches."""
from pathlib import Path
import struct,subprocess,os,sys,json,hashlib
root=Path('/home/icasula/e3-t603-controls2/baseline-1/trace');out=Path(sys.argv[1]);out.mkdir(exist_ok=False);barriers=Path(sys.argv[2]).resolve()
original=root/'shader-7ff4e86f7282c59bda0cb3832aca3df6.spv'
def seed(source,target,pattern):
 w=list(struct.unpack('<%dI'%(source.stat().st_size//4),source.read_bytes()));ops=[];i=5
 while i<len(w):
  n=w[i]>>16;ops.append((w[i]&65535,w[i+1:i+n]));i+=n
 # Assert every fixture-specific ID before inserting uniform entry initialization.
 assert (21,[10,32,0]) in ops and (71,[49,11,27]) in ops and (59,[53,55,4]) in ops
 assert (16,[80,17,8,8,1]) in ops and (43,[10,50,384]) in ops
 bound=w[3]
 def new():
  nonlocal bound
  v=bound;bound+=1;return v
 def op(code,*args):return [((len(args)+1)<<16)|code,*args]
 constants=[]
 def const(v):
  id=new();constants.extend(op(43,10,id,v));return id
 pat=const(pattern);workgroup=const(2);sem=const(264);offsets=[const(k*64) for k in range(6)];eight=const(8)
 vec=new();x=new();y=new();mul=new();lane=new();init=op(61,18,vec,49)+op(81,10,x,vec,0)+op(81,10,y,vec,1)+op(132,10,mul,y,eight)+op(128,10,lane,x,mul)
 for offset in offsets:
  ix=new();ptr=new();init+=op(128,10,ix,lane,offset)+op(65,54,ptr,55,30,ix)+op(62,ptr,pat)
 init+=op(224,workgroup,workgroup,sem)
 result=w[:5];result[3]=bound;declared=False;injected=False
 for code,args in ops:
  if code==54 and not declared:result+=constants;declared=True
  result+=op(code,*args)
  if code==248 and not injected:result+=init;injected=True
 target.write_bytes(struct.pack('<%dI'%len(result),*result))
for label,source in [('original',original),('barriers',barriers)]:
 for pattern,bits in [('zero',0),('one',0x3f800000)]:seed(source,out/(label+'-'+pattern+'.spv'),bits)
exe=out/'op70';cmd=['g++','-std=c++20','-O2','-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include',str(Path(__file__).with_name('isolated_op70.cpp')),'-lvulkan','-o',str(exe)];subprocess.run(cmd,check=True)
env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1');receipt={'command':cmd,'runs':[],'input_files':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.glob('op-70-stage-0-*.bin') if 'post-' not in p.name},'readback':'Only after dispatch; one submit and final wait; ordinary upload/layout barriers retained'}
for label,source,api in [('original',original,0),('original-zero',out/'original-zero.spv',0),('original-one',out/'original-one.spv',0),('api-control',original,1),('barriers',barriers,0),('barriers-zero',out/'barriers-zero.spv',0),('barriers-one',out/'barriers-one.spv',0)]:
 for i in [1,2]:
  rgba=out/f'{label}-{i}.r8'
  with (out/f'{label}-{i}.log').open('w') as f:subprocess.run([str(exe),str(root),str(source),str(rgba),str(api)],env=env,stdout=f,stderr=f,timeout=60,check=True)
  receipt['runs'].append({'case':label,'repeat':i,'shader':str(source),'shader_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'output':str(rgba),'sha256':hashlib.sha256(rgba.read_bytes()).hexdigest()})
 (out/'result.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(label,[x['sha256'] for x in receipt['runs'] if x['case']==label],flush=True)
