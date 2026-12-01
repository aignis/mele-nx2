"""T1567: executable segment coverage, 130 metadata absent, immutable 131."""
from pathlib import Path
import hashlib,json,struct
O=Path('/mnt/v/masseffect/me1-sw2/out/131-work-isa');C=O.parent/'131-work-prepared';E=C/'131-work-ME1-nx2.elf';N=C/'131-work-ME1.nro'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(4*1024*1024),b''):h.update(x)
 return h.hexdigest()
initial={str(p):sha(p) for p in (E,N)};assert initial[str(N)]=='307424f402f9c4bdcf4a4f23d83c9690286bbe8c6ca35d4539e92bea868f24c0'
b=E.read_bytes();phoff,shoff=struct.unpack_from('<QQ',b,32);pe,pn,se,sn,si=struct.unpack_from('<HHHHH',b,54)
ph=[struct.unpack_from('<IIQQQQQQ',b,phoff+i*pe) for i in range(pn)];ss=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*se) for i in range(sn)];ns=ss[si];strings=b[ns[4]:ns[4]+ns[5]]
name=lambda s:strings[s[0]:strings.index(0,s[0])].decode()
assert not any(s[5] and name(s).startswith(('.lift_safe_metadata','.lift_bounded_tail','.lift_bounded_native')) for s in ss)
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
r=json.loads((O/'result.json').read_text());i=json.loads((C/'identity-effective.json').read_text())
assert r['status']=='PASS' and r['build']==i['build_id']=='89acb6b771ee86096c577962571ddcc6'
assert sum(x['section_words'] for x in execs)==r['coverage']['raw_all_executable_words']
assert N.read_bytes()[0x40:0x50].hex()==r['build']
result=dict(status='PASS',executable_segments=execs,all_executable_segments_covered_by_audited_sections_and_padding=True,metadata130_absent=True,candidate_modified=False,binding=initial,physical_validation=False)
(O/'segment-coverage.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
files=sorted(p for p in O.iterdir() if p.is_file() and p.name!='SHA256SUMS')
(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in files))
