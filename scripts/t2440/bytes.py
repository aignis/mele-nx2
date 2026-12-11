"""Bind every non-relocated executable input byte to final LOAD bytes."""
from pathlib import Path
import sys,struct,json,hashlib
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
sys.path.insert(0,str(W/'scripts/t2437'));from common import configuration,sha,load
c=configuration();E=Path(c['output']);b,_,_,ph=read(Path(c['elf']));before=sha(c['elf']);total=0;masked=0;reports=[]
def at(addr,n):
 for p in ph:
  if p[0]==1 and p[1]&1 and p[3]<=addr and addr+n<=p[3]+p[5]:return b[p[2]+addr-p[3]:p[2]+addr-p[3]+n]
 raise AssertionError('outside executable LOAD')
for row in load(E/'changed-input-binding.json'):
 raw,secs,_,_=read(Path(row['path']));assert hashlib.sha256(raw).hexdigest()==row['sha256']
 sh=struct.unpack_from('<Q',raw,40)[0];z,n,ni=struct.unpack_from('<HHH',raw,58);ss=[struct.unpack_from('<IIQQQQIIQQ',raw,sh+i*z) for i in range(n)];ns=ss[ni];names=raw[ns[4]:ns[4]+ns[5]]
 def name(s):return names[s[0]:names.index(0,s[0])].decode()
 masks={}
 for rel in ss:
  if rel[1]!=4 or not ss[rel[7]][2]&4:continue
  for pos in range(rel[4],rel[4]+rel[5],rel[9]):
   off,info,addend=struct.unpack_from('<QQq',raw,pos);typ=info&0xffffffff
   assert typ in (275,277,282,283,549,551),typ
   masks.setdefault(name(ss[rel[7]]),[]).append(off)
 checked=0;excluded=0
 for span in row['linked_spans']:
  s=secs[span['section']];original=raw[s[4]:s[4]+s[5]];linked=at(int(span['address'],16),s[5]);cursor=0
  for off in sorted(masks.get(span['section'],[])):
   assert cursor<=off and off+4<=len(original)
   assert original[cursor:off]==linked[cursor:off],(row['path'],span['section'],cursor,off)
   checked+=off-cursor;excluded+=4;cursor=off+4
  assert original[cursor:]==linked[cursor:],(row['path'],span['section'],cursor)
  checked+=len(original)-cursor
 reports.append(dict(path=row['path'],sha256=row['sha256'],exact_executable_bytes=checked,relocated_bytes_checked_separately=excluded));total+=checked;masked+=excluded
assert sha(c['elf'])==before
r=dict(task='T2440',status='PASS',elf_sha256=before,objects=len(reports),exact_executable_bytes=total,relocated_bytes_checked_separately=masked,objects_coverage=reports)
(E/'unrelocated-bytes.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS unchanged executable bytes',total,'relocated bytes covered separately',masked)
