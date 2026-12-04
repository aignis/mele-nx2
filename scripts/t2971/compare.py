"""Compare packaged executable segments and symbol bodies to failed T2961."""
from pathlib import Path
import struct,json,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/t2971');B=O.parent/'t2961'
sha=lambda b:hashlib.sha256(b).hexdigest()
def execs(p):
 b=p.read_bytes();off=struct.unpack_from('<Q',b,32)[0];z,n=struct.unpack_from('<HH',b,54)
 return [(v[3],b[v[2]:v[2]+v[5]])for i in range(n)if (v:=struct.unpack_from('<IIQQQQQQ',b,off+i*z))[0]==1 and v[1]&1]
def symbols(p):
 b=p.read_bytes();off=struct.unpack_from('<Q',b,40)[0];z,n=struct.unpack_from('<HH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*z)for i in range(n)];r={}
 for s in ss:
  if s[1]!=2:continue
  st=ss[s[6]];strings=b[st[4]:st[4]+st[5]]
  for pos in range(s[4],s[4]+s[5],s[9]):
   nm,info,_,idx,addr,size=struct.unpack_from('<IBBHQQ',b,pos)
   if info&15!=2 or not size or idx>=len(ss):continue
   sec=ss[idx];start=sec[4]+addr-sec[3];name=strings[nm:strings.find(b'\0',nm)].decode(errors='replace');r[name]=dict(address=hex(addr),bytes=size,sha256=sha(b[start:start+size]))
 return r
a=symbols(B/'t2957-package.elf');b=symbols(O/'t2957-package.elf');changes=[dict(name=k,before=a.get(k),after=b.get(k))for k in sorted(a.keys()|b.keys())if a.get(k,{}).get('sha256')!=b.get(k,{}).get('sha256')]
segments=[]
for before,after in zip(execs(B/'t2957-package.elf'),execs(O/'t2957-package.elf')):
 x,y=before[1],after[1];different=[i for i in range(min(len(x),len(y)))if x[i]!=y[i]];segments.append(dict(before_address=hex(before[0]),after_address=hex(after[0]),before_bytes=len(x),after_bytes=len(y),before_sha256=sha(x),after_sha256=sha(y),different_bytes_overlap=len(different),first_difference=hex(different[0])if different else None))
old=(B/'t2957-probe.nro').read_bytes();new=(O/'t2957-probe.nro').read_bytes();assert sha(old)=='48634f75a262a46259230997b69ffe702a48b743ab767e3108173e06574115b4'
def text(b):o,n=struct.unpack_from('<II',b,32);return b[o:o+n]
r=dict(task='T2971',baseline_nro_sha256=sha(old),candidate_nro_sha256=sha(new),nro_text_before_sha256=sha(text(old)),nro_text_after_sha256=sha(text(new)),packaged_executable_segments=segments,changed_function_bodies=changes,scope='Exact packaged bytes; symbol changes include relocation/address shifts, not necessarily semantic edits. New independent ISA verdict required.')
(O/'executable-delta.json').write_text(json.dumps(r,indent=2)+'\n');print('Changed executable function bodies:',len(changes))
