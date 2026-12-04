"""Static ME1FRAME PM4 synchronization coverage; reads metadata/command bytes only."""
from pathlib import Path
import struct,json,hashlib,collections
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3410';O.mkdir(exist_ok=True)
class Cap:
 def __init__(self,path):
  self.path=path;self.f=path.open('rb');self.length=path.stat().st_size;self.ranges=[];self.subs=[];self.truncated=False;self.meta=hashlib.sha256();self.packets=hashlib.sha256();self.bytes_read=0
  def rd(n):
   b=self.f.read(n);assert len(b)==n,'truncated metadata';self.meta.update(b);return b
  h=struct.unpack('<6I',rd(24));assert h[:3]==(0x4631454d,0x454d4152,1)and h[5]==0,'not ME1FRAME v1';assert h[3]<100000 and h[4]<100000
  self.subs=[struct.unpack('<4Q',rd(32))for _ in range(h[3])]
  for i in range(h[4]):
   a,n=struct.unpack('<2Q',rd(16));off=self.f.tell();actual=min(n,max(0,self.length-off));self.truncated|=actual!=n;self.ranges.append((a,actual,off,n));self.f.seek(actual,1)
  assert self.f.tell()==self.length,'trailing bytes'
 def contains(self,a,n):return any(a>=lo and n<=size and a-lo<=size-n for lo,size,_,_ in self.ranges)
 def read(self,a,n):
  assert n<=64*1024*1024,'oversize command buffer'
  for lo,size,off,_ in self.ranges:
   if a>=lo and n<=size and a-lo<=size-n:
    self.f.seek(off+a-lo);b=self.f.read(n);assert len(b)==n;self.bytes_read+=n;self.packets.update(struct.pack('<2Q',a,n)+b);return b
  raise ValueError(f'command range outside capture {a:x}+{n:x}')
def effect(kind,w):
 if kind=='EOP':
  assert len(w)==6,'EOP length';ds=w[3]>>29;assert ds<=4,'EOP unsupported data select';return w[2]|((w[3]&65535)<<32),0 if ds==0 else 4 if ds==1 else 8
 if kind=='EOS':
  assert len(w)==5,'EOS length';cmd=w[3]>>29;assert cmd in [1,2],'EOS unsupported command';return w[2]|((w[3]&65535)<<32),(w[4]>>16)*4 if cmd==1 else 4
 if kind=='WAIT':
  assert len(w)==7,'WAIT length';return (w[2]&0xfffffffc)|(w[3]<<32),4 if w[1]&16 else 0
 if kind=='RELEASE':
  assert len(w)==7,'RELEASE length';ds=w[2]>>29;assert 1<=ds<=5,'RELEASE unsupported data select';return w[3]|(w[4]<<32),(w[5]>>16)*4 if ds==5 else 4 if ds==1 else 8
# Guard the bit fields against false coverage and the no-write EOP case.
assert effect('EOP',[0,0,0x40131008,2<<29,0,0])==(0x40131008,8)
assert effect('EOP',[0,0,0,0,0,0])==(0,0)
assert effect('EOS',[0,0,0x1000,2<<29,0])==(0x1000,4)
assert effect('WAIT',[0,16,0x1003,1,0,0,0])==(0x100001000,4)
assert effect('WAIT',[0,0,0,0,0,0,0])==(0,0)
def scan(c):
 effects=[];errors=[];seen=set();active=set();counts=collections.Counter();budget=[0]
 def walk(a,n,depth=0):
  key=(a,n)
  if depth>32:raise ValueError('IB nesting limit')
  if key in active:raise ValueError('IB cycle')
  if key in seen:return
  assert n%4==0,'unaligned command bytes';b=c.read(a,n);w=struct.unpack('<'+str(n//4)+'I',b);active.add(key);i=0
  while i<len(w):
   h=w[i];typ=h>>30;size=1 if typ==2 else ((h>>16)&16383)+2
   assert typ in [0,2,3],f'unsupported packet type {typ}';assert i+size<=len(w),'truncated packet';budget[0]+=1;assert budget[0]<=2000000,'packet budget';v=w[i:i+size];op=(h>>8)&255 if typ==3 else None
   if typ==3:
    counts[hex(op)]+=1
    kind={0x47:'EOP',0x48:'EOS',0x3c:'WAIT',0x49:'RELEASE'}.get(op)
    if kind:
     dst,nb=effect(kind,v);effects.append(dict(wait_function=(v[1]&7)if kind=='WAIT'else None,kind=kind,packet_address=a+i*4,address=dst,bytes=nb,memory_effect=nb>0,covered=c.contains(dst,nb)if nb else True,below_harness_minimum=bool(nb and dst<0x400000)))
    if op in [0x33,0x3f]:
     assert size==4,'conditional/nonstandard IB is unresolved';dst=v[1]|((v[2]&65535)<<32);nb=(v[3]&0xfffff)*4;walk(dst,nb,depth+1)
   i+=size
  active.remove(key);seen.add(key)
 for idx,(d,nb,cc,cb)in enumerate(c.subs):
  for label,a,n in [('DCB',d,nb),('CCB',cc,cb)]:
   if n:
    try:walk(a,n)
    except (ValueError,AssertionError)as e:errors.append(dict(submit=idx,buffer=label,address=a,error=str(e)))
 missing=[x for x in effects if x['memory_effect']and not x['covered']];below=[x for x in effects if x['below_harness_minimum']]
 return dict(path=str(c.path),file_bytes=c.length,metadata_sha256=c.meta.hexdigest(),command_reads_sha256=c.packets.hexdigest(),command_bytes_read=c.bytes_read,range_count=len(c.ranges),ranges=[dict(guest=a,bytes=n,declared_bytes=dn)for a,n,_,dn in c.ranges],submit_count=len(c.subs),submits=c.subs,truncated=c.truncated,packets_scanned=budget[0],opcode_counts=dict(counts),unique_buffers=len(seen),effects=effects,missing_effects=missing,below_harness_effects=below,unresolved=errors,captured_sync_coverage=not missing and not errors and not c.truncated and budget[0]>0,passes_static_sync_coverage=not missing and not below and not errors and not c.truncated and budget[0]>0)
paths=[]
for s in (O/'discovered-paths.txt').read_text(encoding='utf-8-sig').splitlines():
 s=s.replace('\\','/');assert s.startswith('V:/');paths.append(Path('/mnt/v')/s[3:])
assert len(paths)==55,len(paths);rows=[]
for path in paths:
 try:
  c=Cap(path);r=scan(c);c.f.close()
 except Exception as e:r=dict(path=str(path),parse_error=str(e),passes_static_sync_coverage=False)
 rows.append(r);print(path.name,len(r.get('missing_effects',[])),len(r.get('unresolved',[])),r['passes_static_sync_coverage'],flush=True)
control=next(r for r in rows if r['path'].endswith('/e3-windows-bank-20261124-0645/generic-flip_001.me1cap'));assert len(control['missing_effects'])==5 and {e['address']for e in control['missing_effects']}=={0x40131000,0x40131008,0x40131010,0x49200000,0x49200008},'T3403 independent control mismatch'
(O/'coverage.json').write_text(json.dumps(rows,indent=2));ranked=sorted(rows,key=lambda x:(bool(x.get('parse_error')),x.get('packets_scanned',0)==0,len(x.get('unresolved',[])),len(x.get('missing_effects',[])),len(x.get('below_harness_effects',[])),-x.get('packets_scanned',0)));passed=[r for r in rows if r['passes_static_sync_coverage']]
U=Path('/home/icasula/e3-t5-f952-20261123');decoder_headers={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in [U/'upstream/src/video_core/amdgpu/pm4_cmds.h',U/'upstream/src/video_core/amdgpu/pm4_opcodes.h',U/'adapter/renderer/replay/capture.h']}
result=dict(decoder_headers=decoder_headers,task='T3410',captures=55,passing_static_sync_coverage=len(passed),capture_contains_all_sync_effects=sum(r.get('captured_sync_coverage',False)for r in rows),empty_command_captures=sum(r.get('packets_scanned',0)==0 for r in rows),captures_missing_sync_bytes=sum(bool(r.get('missing_effects'))for r in rows),candidates=[r['path']for r in passed],best=[{k:v for k,v in x.items()if k in ['path','packets_scanned','unique_buffers','unresolved','missing_effects','below_harness_effects','captured_sync_coverage','parse_error','passes_static_sync_coverage']}for x in ranked[:5]],coverage_sha256=hashlib.sha256((O/'coverage.json').read_bytes()).hexdigest(),limits=['Static union of available submitted and indirect packets, not proof of executed paths or resource versions','No game resource bytes read, copied, filled or combined; only metadata and command buffers read','No F4 equivalence or F4-22 PASS','No candidate executed by this inventory script'])
(O/'receipt.json').write_text(json.dumps(result,indent=2));print('SUMMARY',len(rows),'passing',len(passed))
