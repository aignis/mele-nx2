#!/usr/bin/env python3
"""Native test of incremental capture reconstruction; no QEMU required."""
from pathlib import Path
import json,struct,subprocess,sys
root=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
cc=['cc','-O2','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-DME1_JOBDUMP','-I'+str(root/'runtime/switch/source'),str(Path(__file__).with_name('fixture.c')),'-Wl,--gc-sections','-pthread','-o',str(out/'fixture')]
subprocess.run(cc,check=True);subprocess.run([str(out/'fixture'),str(out)],check=True)
def read(path):
 with path.open('rb') as f:
  h=struct.unpack('<6I',f.read(24));assert h[:3]==(0x4631454d,0x454d4152,1)
  submits=[struct.unpack('<4Q',f.read(32)) for _ in range(h[3])];ranges=[]
  for _ in range(h[4]):
   a,n=struct.unpack('<2Q',f.read(16));d=f.read(n);assert len(d)==n;ranges.append((a,d))
  assert not f.read(1)
  return submits,ranges
cpu=bytearray(262144);gpu=bytearray(cpu);counts=[]
for i in range(1,4):
 subs,ranges=read(out/('flip_%03d.me1cap'%i));assert subs==[(65536,8,0,0)];counts.append(len(ranges))
 for a,data in ranges:
  # Apply only differences against CPU shadow; unchanged zero bytes must keep GPU history.
  for k,value in enumerate(data):
   if i==1 or cpu[a+k]!=value:gpu[a+k]=value
  cpu[a:a+len(data)]=data
 if i==1:
  assert cpu[65546]==42;gpu[13]=91
 else:assert cpu[65546]==0 and cpu[131079]==73 and gpu[13]==91
assert counts==[1,2,0]
(out/'result.json').write_text(json.dumps(dict(passed=True,range_counts=counts,changed_to_zero=True,unchanged_GPU_history_preserved=True,compile=cc),indent=2))
print('T283_NATIVE_CAPTURE PASS')
