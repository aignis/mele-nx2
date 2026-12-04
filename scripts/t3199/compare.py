"""T3196 adaptation: candidate map LOAD hashes vs immutable T2643 census.
python scripts/t3199/compare.py CANDIDATE.map OUTPUT.json [RESOLUTION.json]
RESOLUTION optionally maps logical LOAD paths to staged physical candidate files.
Changed archives conservatively select every retained member contribution.
"""
import hashlib,json,re,sys
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def parse(path):
 lines=Path(path).read_text().splitlines();start=next(i for i,l in enumerate(lines) if 'Linker script and memory map' in l);section='';rows=[]
 for i,l in enumerate(lines):
  m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
  if m:section=m[1]
  m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
  if m and i>=start and int(m[2],16)>0:rows.append(dict(input=m[3],section=section,address=int(m[1],16),bytes=int(m[2],16)))
 loads={l[5:].strip() for l in lines if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'}
 return loads,rows
def baseline():
 explicit=json.loads((R/'out/t2643/identity.json').read_text())['selected']['switch'];implicit=json.loads((R/'out/t2643/isa/implicit-inputs.json').read_text());result=dict(explicit)
 for p,h in implicit.items():
  if p in result:assert result[p]==h,'conflicting declared input'
  result[p]=h
 return result
def compare(path,resolution=None):
 resolution=resolution or {};base=baseline();loads,rows=parse(path);actual={p:sha(resolution.get(p,p)) for p in loads}
 changed=[dict(input=p,physical=resolution.get(p,p),before=base.get(p),after=h,reason='same path changed bytes' if p in base else 'new input') for p,h in sorted(actual.items()) if base.get(p)!=h]
 removed=sorted(set(base)-loads);changedpaths={r['input'] for r in changed}
 spans=[r for r in rows if r['input'] in changedpaths or any(r['input'].startswith(p+'(') for p in changedpaths)]
 return dict(status='DELTA_IDENTIFIED_NOT_ISA_PASS',map=str(path),map_sha256=sha(path),parsed_records=len(rows),baseline_inputs=len(base),candidate_inputs=len(loads),changed=changed,removed=removed,relocated_contributions=spans,unmapped_changed=[p for p in changedpaths if not any(r['input']==p or r['input'].startswith(p+'(') for r in spans)],baseline_files={p:sha(R/p) for p in ('out/t2643/identity.json','out/t2643/isa/implicit-inputs.json')},limits='Hash actual bytes, including identical logical names. Map only identifies audit work: audit changed input objects and selected executable ELF contributions after relocation; no ISA acceptance here. Archive changes conservatively select all contributed members.')
if __name__=='__main__':
 result=compare(Path(sys.argv[1]),json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv)>3 else None);Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n');print('changed',len(result['changed']),'removed',len(result['removed']),'contributions',len(result['relocated_contributions']))
