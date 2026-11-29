"""Validate all consumed fields and strict canonical binary roundtrips."""
from pathlib import Path
import argparse,struct,json,re,hashlib
p=argparse.ArgumentParser();p.add_argument('results');p.add_argument('--physical',action='store_true');p.add_argument('--package');a=p.parse_args();D=Path(a.results)
text=(D/'probe.log').read_text();m=re.search(r'^RESULT PASS real=(\d+) mutations=4096 covered=186/186 soak_requested=(\d+) soak_elapsed_ns=(\d+) output_roundtrip=PASS local_core_only=1$',text,re.M);assert m,'missing complete PASS'
if a.package:
 P=Path(a.package);build=json.loads((P/'build.json').read_text());assert 'source='+build['source_id']+' ' in text,'source identity differs'
 data=json.loads((P/'data-manifest.json').read_text())
if a.physical:
 assert a.package,'physical validation requires the exact source/data package'
 assert 'PLATFORM Switch2 counter_hz=31250000 ' in text,'not a physical Switch2 log'
 assert int(m[2])>=600 and int(m[3])>=600_000_000_000,'600-second soak incomplete'
assert len(re.findall(r'^VERIFY case=\d+ real=PASS mutations=128 ordered_writes=PASS roundtrip=PASS$',text,re.M))==32
assert len(re.findall(r'^TIMING round=\d+ .*verifier=OFF adapter=INCLUDED local_core_only=1$',text,re.M))==8
for i in range(32):
 outputs=[];traces=[]
 for variant,name in enumerate(['arm64','cpp']):
  raw=(D/f'case-{i:02d}-{name}.bin').read_bytes();magic,case,path,rip=struct.unpack_from('<4Q',raw);assert (magic,case,path,rip)==(0x5431313131000001,i,variant,0x6053af)
  cursor=848;records=[]
  for _ in range(7):
   addr,n=struct.unpack_from('<2Q',raw,cursor);cursor+=16;assert 0<n<=8192;records.append((addr,raw[cursor:cursor+n]));cursor+=n
  assert cursor==len(raw),'truncated/trailing output'
  encoded=struct.pack('<4Q',magic,case,path,rip)+raw[32:848]+b''.join(struct.pack('<2Q',addr,len(data))+data for addr,data in records)
  assert encoded==raw,'binary roundtrip mismatch';outputs.append(raw[32:])
  trace=(D/f'case-{i:02d}-{name}.writes').read_bytes();h=struct.unpack_from('<4Q',trace);assert h[:3]==(0x5431313131570001,i,variant) and len(trace)==32+24*h[3]
  writes=list(struct.iter_unpack('<3Q',trace[32:]));assert all(n in [2,4] and v<(1<<(n*8)) for addr,n,v in writes)
  assert struct.pack('<4Q',*h)+b''.join(struct.pack('<3Q',*w) for w in writes)==trace;traces.append(writes)
 if a.package:
  f=data['files'][2+2*i];raw=(P/'romfs/t1111'/f['name']).read_bytes();assert hashlib.sha256(raw).hexdigest()==f['sha256']
  regs=[8,9,10,11,12,13,14,15,19,20,21,22,23,24,25,26,27]
  expected=b''.join(raw[32+r*8:40+r*8] for r in regs)+raw[280:288]+raw[288:800]+raw[800:960]
  offset=960
  for _ in range(7):
   addr,n,ok=struct.unpack_from('<3Q',raw,offset);offset+=24;assert ok==1;expected+=struct.pack('<2Q',addr,n)+raw[offset:offset+n];offset+=n
  assert offset==len(raw) and outputs[0]==expected,'captured consumed output differs'
 assert outputs[0]==outputs[1],f'consumed fields differ case {i}'
 assert traces[0]==traces[1],f'ordered writes differ case {i}'
print(json.dumps(dict(status='PASS',states=32,mutations=4096,coverage='186/186',physical=a.physical,whole_frame='NOT MEASURED',log_sha256=hashlib.sha256((D/'probe.log').read_bytes()).hexdigest())))
