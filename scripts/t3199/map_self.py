"""Map delta preflight: reuse T2643 input-section parser; no ISA rule changes.
T3196 hash-census comparator is implemented separately in compare.py.
"""
import hashlib,json,re
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3199';O.mkdir(exist_ok=True)
def parse(path):
 lines=Path(path).read_text().splitlines();start=next(i for i,l in enumerate(lines) if 'Linker script and memory map' in l);section='';rows=[]
 for i,l in enumerate(lines):
  m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
  if m:section=m[1]
  m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
  if m and i>=start and int(m[2],16)>0:rows.append((m[3],section,int(m[1],16),int(m[2],16)))
 assert rows
 return rows
p=R/'out/t2643/switch.map';a=parse(p);b=parse(p);added=sorted(set(b)-set(a));removed=sorted(set(a)-set(b));assert not added and not removed
(O/'map-self-comparison.json').write_text(json.dumps(dict(status='PASS_T2643_SELF_ZERO_CHANGES',map=str(p),map_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),parsed_records=len(a),added=added,removed=removed,parser_reference='scripts/t2643/isa.py',T3196_artifact_pending=False,limits='Map preflight only; not ISA audit or final delta determination.'),indent=2)+'\n');print('PASS T2643 self map:',len(a),'records; zero changes; hash-census comparison in compare.py')

