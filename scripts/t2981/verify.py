from pathlib import Path
import struct,json,hashlib,sys
sha=lambda b:hashlib.sha256(b).hexdigest()
def function(path,name):
 b=Path(path).read_bytes();off=struct.unpack_from('<Q',b,40)[0];size,num=struct.unpack_from('<HH',b,58);sections=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*size) for i in range(num)]
 syms=[]
 for sec in sections:
  if sec[1]!=2:continue
  strings=sections[sec[6]];st=b[strings[4]:strings[4]+strings[5]]
  for pos in range(sec[4],sec[4]+sec[5],sec[9]):
   n,info,other,idx,value,length=struct.unpack_from('<IBBHQQ',b,pos);nm=st[n:st.index(b'\0',n)].decode();syms.append((nm,info>>4,idx,value,length))
 symbol=next(s for s in syms if s[0]==name);idx,start=symbol[2:4];section=sections[idx]
 end=min([s[3] for s in syms if s[1] and s[2]==idx and s[3]>start]+[section[5]])
 raw=bytearray(b[section[4]+start:section[4]+end]);relocations=[]
 for sec in sections:
  if sec[1]!=4 or sec[7]!=idx:continue
  for pos in range(sec[4],sec[4]+sec[5],sec[9]):
   address,info,addend=struct.unpack_from('<QQq',b,pos)
   if start<=address<end:
    raw[address-start:address-start+4]=b'\0'*4;relocations.append((address-start,info&0xffffffff,addend,syms[info>>32][0]))
 return bytes(raw),relocations
out=Path(sys.argv[1]);root=Path('/mnt/v/masseffect/me1-sw2');manifest=root/'out/t2592-thor-01/thor-manifest.json';m=json.loads(manifest.read_text())
def walk(x):
 if isinstance(x,dict):
  yield x
  for v in x.values():yield from walk(v)
 elif isinstance(x,list):
  for v in x:yield from walk(v)
rows=[]
for n,pc in [('386','1753e10'),('245','e90700'),('149','771910')]:
 path=root/('out/t2354-f41/thor/code_'+n+'.o');digest=sha(path.read_bytes());assert any(v.get('path')==str(path) and v.get('sha256')==digest for v in walk(m)),path
 a,ra=function(path,'_fn_0x'+pc);b,rb=function(out/'native.o','_fn_0x'+pc)
 assert a==b,(pc,len(a),len(b),[(i,x,y) for i,(x,y) in enumerate(zip(a,b)) if x!=y][:8])
 assert ra==rb,(pc,ra,rb)
 checked,rc=function(out/'native.o','_checked_fn_0x'+pc)
 rc=[(*x[:3],x[3].replace('_checked_fn_','_fn_').replace('_recomp_indirect_call_checked','_recomp_indirect_call')) for x in rc]
 assert checked==a and rc==ra,(pc,'checked body mismatch')
 rows.append(dict(pc=pc,accepted_object=str(path),accepted_sha256=digest,masked_body_sha256=sha(a),body_bytes=len(a),relocations=ra,equal=True))
callback,relocs=function(out/'native.o','_recomp_indirect_call')
assert callback==struct.pack('<III',0xd2800033,0x9100235a,0xd65f03c0) and not relocs
r=dict(timed_callback='PASS three instructions, no counter',status='PASS_ACCEPTED_F4_OBJECT_PARITY',manifest_sha256=sha(manifest.read_bytes()),native_object_sha256=sha((out/'native.o').read_bytes()),rows=rows)
(out/'accepted-object-parity.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
