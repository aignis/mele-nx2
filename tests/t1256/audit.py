from pathlib import Path
import struct,json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'out/t1256';B=Path('/home/icasula/e2-t1214-profiler/runtime/switch/build-104-profiler-off-ME1')
def contents(path):
 d=path.read_bytes();off=struct.unpack_from('<Q',d,40)[0];sz,n,si=struct.unpack_from('<HHH',d,58);ss=[struct.unpack_from('<IIQQQQIIQQ',d,off+i*sz) for i in range(n)]
 def data(i):v=ss[i];return d[v[4]:v[4]+v[5]]
 def string(tab,pos):return tab[pos:].split(b'\0')[0].decode()
 names=[string(data(si),v[0]) for v in ss];alloc={};reloc={}
 for i,v in enumerate(ss):
  if v[2]&2:alloc[names[i]]=(v[1],v[5],data(i).hex() if v[1]!=8 else '')
  if v[1]==4 and ss[v[7]][2]&2:
   syms=data(v[6]);strings=data(ss[v[6]][6]);entries=[]
   for p in range(0,v[5],v[9]):
    offset,info,addend=struct.unpack_from('<QQq',data(i),p);sym=struct.unpack_from('<IBBHQQ',syms,(info>>32)*24);name=string(strings,sym[0]);index=sym[3]
    if not name and index<len(names):name=names[index]
    entries.append((offset,info&0xffffffff,name,addend))
   reloc[names[i]]=entries
 return dict(allocated=alloc,relocations=reloc)
result={}
for f in (O/'control').glob('*.o'):
 original=B/f.name;a,b=contents(f),contents(original);assert a==b,f.name
 result[f.name]={'status':'PASS allocated bytes sizes and normalized relocations','reference_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),'control_sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
assert len(result)==4
(O/'audit.json').write_text(json.dumps(result,indent=2));print('Exact104 control: 4/4 allocated sections and relocations PASS')
