from pathlib import Path
import csv,json,hashlib,re
p=Path(__file__).resolve().parent;aa=p/'aa-e2-verified';rows=[]
def h(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for stop in [9,10,11]:
 a=aa/f'A-stop{stop}';b=aa/f'B-stop{stop}'
 assert all(h(q)==h(b/q.name) for q in a.glob('module-d*.spv'))
 for d in [a,b]:
  log=(d/'stdout.log').read_text()+(d/'stderr.log').read_text()
  assert 'subgroup=32 target=-1' in log and 'cache=NONE' in log and 'E3_COMPLETE' in log
  assert all(k not in log for k in ['VUID-','Validation Error','UNRESOLVED','UNBOUND','E3_EXCEPTION'])
  bindings=[];stripes=[]
  for l in log.splitlines():
   if l.startswith('E3_BIND '):bindings.append({k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',l)})
   if l.startswith('E3_DETILE_STRIPE '):stripes.append({k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',l)})
  assert bindings and stripes
  for z in bindings:assert z['descriptor_offset']%16==0 and z['residual']<16 and z['guest']==z['union']+z['descriptor_offset']+z['residual']
  uv=[z for z in bindings if z['guest'] in [0x58a7d8c0,0x59fe31c0]];assert uv
  for z in uv:assert z['descriptor_offset']==146880 and z['logical_bytes']==73440 and z['union']==z['guest']-146880
  for z in stripes:assert z['groups']<=z['max_groups'] and z['row']%8==0 and z['rows']%8==0
  vals=list(d.glob('val-d*.log'));assert len(vals)==12 and not any(q.stat().st_size for q in vals)
  rows.append(dict(run=d.name,guest_bindings=len(bindings),uv_alias_bindings=uv,detile_stripes=stripes,spirv_validations=12,vulkan_errors=0,full_completion=True,modules_identical_A_B=True))
comp=json.loads((aa/'comparisons.json').read_text());assert len(comp)==25 and not any(r['different_bytes'] for r in comp)
assert sorted(int(r['bytes']) for r in comp if r['kind']=='buffer')==[73440,146880,220320]
(aa/'binding-module-audit.json').write_text(json.dumps(rows,indent=2));print('AUDIT PASS:25 full resources,72 SPIR-V validations,0 differences,aliases intact')
