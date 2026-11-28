"""Static effective-module assertions and legal atomic ordering counterexample, not lane telemetry."""
from pathlib import Path
import struct,json,hashlib
r=Path(__file__).resolve().parents[2];e=r/'tests/t770/evidence';b=(e/'effective-931fd64a.spv').read_bytes()
assert hashlib.sha256(b).hexdigest()=='4a041d9b6b6dbc67bff92959ad1469e02784e72afd3b9eb0a05c31bb74a7a5fa'
w=struct.unpack('<%dI'%(len(b)//4),b);ops=[];i=5
while i<len(w):
 n=w[i]>>16;assert n;ops.append((w[i]&65535,list(w[i+1:i+n])));i+=n
assert (16,[108,17,64,1,1]) in ops and (16,[108,4461,32]) in ops
assert (199,[10,2093,249,1673]) in ops # (lane >> 3) & 3
assert (194,[10,1673,241,249]) in ops
andop=(240,[10,2141,2140,29,30,2138]);addop=(234,[10,2145,2144,29,30,2136])
assert andop in ops and addop in ops
ia=ops.index(andop);ib=ops.index(addop);assert not any(op==224 for op,a in ops[ia:ib])
constants={a[1]:a[2] for op,a in ops if op==43 and len(a)==3}
assert constants[2138]==0xe000 and constants[1004]==2112
# Four packed loads each containing two homogeneous 128 samples.
p=128|(128<<16);part=((((p+p+constants[2123])&constants[2127])+constants[2130]+((p+p+constants[2123])&constants[2127]))>>2)&255
assert part==128
# Eight contiguous lanes target each accumulator. Each has AND then ADD, no inter-lane ordering.
def schedule(chunks):
 value=0;events=[]
 for lanes in chunks:
  for lane in lanes:before=value;value&=0xe000;events.append([lane,'AND',before,value])
  for lane in lanes:before=value;value+=part;events.append([lane,'ADD',before,value])
 return value,events
full=schedule([range(8)]);split=schedule([range(4),range(4,8)])
assert full[0]==1024 and split[0]==512
result=dict(status='EFFECTIVE_MODULE_RECOVERED_CAUSAL_SCHEDULE_NOT_MEASURED',sha256=hashlib.sha256(b).hexdigest(),workgroup=[64,1,1],required_subgroup_size=32,participants_per_accumulator=8,expected_uniform_partial=part,full_wave_schedule=full,split_schedule=split,interpretation='AtomicAnd clears previous contributions if a later participant executes AND after earlier ADD. Legal inter-invocation ordering counterexample reproduces 512. Does NOT establish actual execution order or actual shared load operands. Groups of eight fit within requested subgroup32; crossing subgroups is not established.',missing='Per-lane branch participation, four packed LDS loads, AtomicAnd/IAdd return values and final load, linked to frame2 pass10 block14. No additional capture executed.',synchronization='Workgroup barrier after atomic pair, none between pair; a later barrier cannot recover erased contributions. Adding a barrier between atomics would require proof of uniform control flow.',scope='No runtime fix, LDS expansion, NRO, FTP or integration73.')
(e/'reduction.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
