"""T1556: immutable metadata permissions and executable segment inventory, no candidate writes."""
from pathlib import Path
import hashlib,json,struct
O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-dispatch-isa');C=O.parent/'130-bounded-dispatch-prepared';E=C/'130-bounded-dispatch-ME1-nx2.elf';N=C/'130-bounded-dispatch-ME1.nro'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(4*1024*1024),b''):h.update(x)
 return h.hexdigest()
initial={str(p):sha(p) for p in (E,N)};assert initial[str(N)]=='a899381923733511884483c28817281430410b279fb2a4d445c0e27af2373ff7'
b=E.read_bytes();phoff,shoff=struct.unpack_from('<QQ',b,32);pe,pn,se,sn,si=struct.unpack_from('<HHHHH',b,54)
ph=[struct.unpack_from('<IIQQQQQQ',b,phoff+i*pe) for i in range(pn)];ss=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*se) for i in range(sn)];ns=ss[si];strings=b[ns[4]:ns[4]+ns[5]]
name=lambda s:strings[s[0]:strings.index(0,s[0])].decode()
wanted={'.lift_safe_metadata_v2':208110*32,'.lift_bounded_tail_v2':24863*32,'.lift_bounded_native_v2':5213*16};metadata=[]
for s in ss:
 if name(s) not in wanted:continue
 assert s[2]&2 and not s[2]&5 and s[5]==wanted[name(s)]
 owners=[p for p in ph if p[0]==1 and p[3]<=s[3] and s[3]+s[5]<=p[3]+p[5]];assert len(owners)==1 and owners[0][1]==4
 metadata.append(dict(section=name(s),address=hex(s[3]),bytes=s[5],section_flags=s[2],segment_flags=owners[0][1]))
assert len(metadata)==3
assert not any(name(s) in {'.lift_safe_metadata','.lift_bounded_tail'} and s[5] for s in ss)
execs=[]
for p in ph:
 if p[0]!=1 or not p[1]&1:continue
 assert not p[1]&2 and p[2]%4==0 and p[5]%4==0
 sections=sorted([s for s in ss if s[2]&4 and p[2]<=s[4] and s[4]+s[5]<=p[2]+p[5]],key=lambda s:s[4]);assert sections
 pos=p[2];gaps=[]
 for s in sections:
  assert s[4]>=pos
  if s[4]>pos:gaps.append((pos,s[4]))
  pos=s[4]+s[5]
 if pos<p[2]+p[5]:gaps.append((pos,p[2]+p[5]))
 gap_bytes=0
 for lo,hi in gaps:
  gap=b[lo:hi];assert lo%4==0 and len(gap)%4==0
  assert all(w[0] in (0,0xd503201f) for w in struct.iter_unpack('<I',gap)),('nonpadding executable gap',hex(lo),len(gap))
  gap_bytes+=len(gap)
 execs.append(dict(address=hex(p[3]),bytes=p[5],words=p[5]//4,sections=[name(s) for s in sections],section_words=sum(s[5]//4 for s in sections),padding_words=gap_bytes//4,padding_only_zero_or_A64_NOP=True))
assert execs
for p,h in initial.items():assert sha(Path(p))==h
result=dict(status='PASS',metadata=metadata,executable_segments=execs,all_executable_segments_covered_by_audited_sections_and_padding=True,candidate_modified=False,binding=initial,physical_validation=False)
(O/'metadata-permissions.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
