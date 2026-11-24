from pathlib import Path
import csv,json,hashlib,re
p=Path(__file__).resolve().parent
rows=[];audits=[]
for stop in [9,10,11]:
 a=p/f'normal-v3-A-stop{stop}';b=p/f'normal-v3-B-stop{stop}'
 ma=list(csv.DictReader((a/'resources.tsv').open(),delimiter='\t'));mb=list(csv.DictReader((b/'resources.tsv').open(),delimiter='\t'))
 if ma!=mb:raise SystemExit(f'Resource identity mismatch after d{stop}')
 for m in ma:
  x=(a/m['file']).read_bytes();y=(b/m['file']).read_bytes()
  if len(x)!=len(y) or len(x)!=int(m['bytes']):raise SystemExit('Incomplete resource coverage')
  hx=hashlib.sha256(x).hexdigest();hy=hashlib.sha256(y).hexdigest();different=0;first=None
  if hx!=hy:
   for i,(xx,yy) in enumerate(zip(x,y)):
    if xx!=yy:
     different+=1
     if first is None:first=i
  rows.append({**m,'after_dispatch':stop,'coverage_bytes':len(x),'coverage_fraction':1.0,'different_bytes':different,'first_difference_offset':first,'sha256_A':hx,'sha256_B':hy,'nonzero_bytes':len(x)-x.count(0)})
 for folder in [a,b]:
  log=(folder/'stdout.log').read_text()+(folder/'stderr.log').read_text()
  errors=[t for t in ['VUID-','Validation Error','UNRESOLVED','UNBOUND','SKIP','E3_EXCEPTION'] if t in log]
  if errors:raise SystemExit(f'{folder.name}: {errors}')
  binds=[];stripes=[]
  for line in log.splitlines():
   if line.startswith('E3_BIND '):binds.append({k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)})
   if line.startswith('E3_DETILE_STRIPE '):stripes.append({k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)})
  for z in binds:
   if z['descriptor_offset']%16 or z['residual']>=16 or z['guest']!=z['union']+z['descriptor_offset']+z['residual']:raise SystemExit('Invalid aligned binding')
  for z in stripes:
   if z['groups']>z['max_groups'] or z['row']%8 or z['rows']%8:raise SystemExit('Invalid detiler stripe')
  uv=[z for z in binds if z['guest'] in [0x58a7d8c0,0x59fe31c0]]
  for z in uv:
   if z['descriptor_offset']!=146880 or z['union']!=z['guest']-146880 or z['logical_bytes']!=73440:raise SystemExit('UV alias not preserved')
  for q in folder.glob('module-d*.spv'):
   other=(b if folder==a else a)/q.name
   if q.read_bytes()!=other.read_bytes():raise SystemExit('SPIR-V differs between normal repetitions')
  vals=list(folder.glob('val-d*.log'))
  if len(vals)!=12 or any(q.stat().st_size for q in vals):raise SystemExit('SPIR-V validation incomplete')
  audits.append({'run':folder.name,'guest_bindings':len(binds),'uv_alias_bindings':uv,'detile_stripes':stripes,'zero_unresolved':True,'vulkan_validation_errors':0,'spirv_validations':len(vals),'spirv_identical_between_repeats':True,'full_completion':'E3_COMPLETE' in log})
(p/'final-comparison.json').write_text(json.dumps(rows,indent=2));(p/'final-binding-audit.json').write_text(json.dumps(audits,indent=2))
changed=[x for x in rows if x['different_bytes']]
print(f'{"FAIL" if changed else "PASS"}: {len(rows)} complete resources, {sum(x["different_bytes"] for x in rows)} differing bytes')
if changed:print('First divergent observed prefix:',min(x['after_dispatch'] for x in changed));raise SystemExit(1)
