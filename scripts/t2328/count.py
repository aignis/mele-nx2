"""Count emitted AF/PF stores and context accesses by guest instruction site."""
from pathlib import Path
import json,re,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2328-af-variant';C=R/'out/t2273-jump-metadata';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def sites(text):
 out={};pc=None;fn=None
 for line in text.splitlines():
  f=re.match('_fn_0x([0-9a-f]+):',line)
  if f:fn=f[1]
  m=re.match('    // 0x([0-9a-f]+): ',line)
  if m:pc=(fn,m[1]);out[pc]=dict(AF=0,PF=0,context=0)
  if pc is not None:
   for k,pat in [('AF','strb w5, [x6, #0x9d]'),('AF','strb wzr, [x6, #0x9d]'),('PF','strb w4, [x6, #0x9c]'),('PF','strb wzr, [x6, #0x9c]'),('context','bl _recomp_guest_context_v2')]:
    if pat in line:out[pc][k]+=1
 return out
rows=[];totals={k:dict(before=0,after=0,eliminated_sites=0,preserved_writer_sites=0,new_writer_sites=0) for k in ['AF','PF','context']}
for new in sorted((O/'emitted').glob('code_*/*.s')):
 old=C/'emitted'/new.parent.name/new.name;a=sites(old.read_text());b=sites(new.read_text());assert a.keys()==b.keys()
 metadata=new.parent/'jump-tables.json';prior=old.parent/'jump-tables.json';assert json.loads(metadata.read_text())==json.loads(prior.read_text())
 counts={}
 for key in totals:
  x=dict(before=sum(s[key] for s in a.values()),after=sum(s[key] for s in b.values()),eliminated_sites=sum(a[p][key]>0 and b[p][key]==0 for p in a),preserved_writer_sites=sum(a[p][key]>0 and b[p][key]>0 for p in a),new_writer_sites=sum(a[p][key]==0 and b[p][key]>0 for p in a))
  counts[key]=x
  for k,v in x.items():totals[key][k]+=v
 rows.append(dict(chunk=new.parent.name,source_sha256=sha(new),control_source_sha256=sha(old),jump_tables_sha256=sha(metadata),counts=counts))
assert len(rows)==465
sites_count=sum(len(json.loads((O/'emitted'/x['chunk']/'jump-tables.json').read_text()) or []) for x in rows);assert sites_count==8300
(O/'emission-comparison.json').write_text(json.dumps(dict(task='T2328',generator='59d35b1a',control_generator='42b08eee',numbered_chunks=465,synthetic='Conserved separately by exact normalized source and object hash',jump_table_sites_equal=sites_count,totals=totals,rows=rows,limits=['Static emitted store/call sites; no dynamic execution weight or performance attribution.','Preserved means writer retained, including boundaries/unknowns/consumers; not an enumeration of every solver reason.']),indent=2)+'\n')
print('EMISSION',totals,'JumpTables',sites_count,flush=True)
