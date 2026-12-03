"""Prepared read-only final F4 gate. Default dispatch hole blocks final approval."""
from pathlib import Path
import sys,json,struct,re,subprocess,datetime
from common import configuration,sha,load,certificates,classify,dispatch_gate
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t2041'));from elf import read as readelf
c=configuration();R=Path(c['root']);O=Path(c['elf']).parent;E=Path(c['output']);E.mkdir(exist_ok=True)
def put(n,x):(E/n).write_text(json.dumps(x,indent=2)+'\n')
certs,proofs=certificates(R)
paths={k:Path(c[k]) for k in ['elf','raw_elf','nro','map','verification','check_nro_log','link_index']}
before={k:sha(p) for k,p in paths.items()}
v=load(paths['verification']);assert v['check_nro']=='PASS_STRUCTURAL' and 'RESULT: PASS' in paths['check_nro_log'].read_text()
known={Path(x.get('path',n)).name:x['sha256'] for n,x in v['artifacts'].items()}
for k in ['elf','raw_elf','nro','map']:assert before[k]==known[paths[k].name]
tls=dispatch_gate(c,certs)
base=R/'out/t2330-af';parent=load(base/'isa-t2334.json');ip=base/'isa-evidence-t2334/input-delta.json'
assert sha(ip)==parent['proof_sha256']['input-delta.json'];baseline={x['sha256'] for x in load(ip)['inputs']}
m=load(Path(c['prepared_inventory']));expected=dict(m['inputs'])
for recipe in c['replacements']:
 for row in load(recipe)['rows']:
  old=row['replaces'];aliases=[p for p,h in expected.items() if Path(p).name==Path(old['object']).name and h==old['object_sha256']];assert len(aliases)==1,aliases
  assert expected.pop(aliases[0])==old['object_sha256'];expected[row['object']]=row['object_sha256']
lines=paths['map'].read_text().splitlines();loads=[x[5:].strip() for x in lines if x.startswith('LOAD ') and x[5:].strip()!='linker stubs'];unique=list(dict.fromkeys(loads));assert set(expected)<=set(unique)
indexdoc=load(paths['link_index']);index=indexdoc['switch']['inputs'] if 'switch' in indexdoc else indexdoc['inputs'];assert set(index)<=set(unique)
rows=[];changes=[]
for p in unique:
 h=sha(p)
 if p in expected:assert h==expected[p]
 if p in index:assert h==index[p]
 kind=classify(p,h,baseline,certs);row=dict(path=p,sha256=h,ISA=kind)
 if kind=='CERTIFIED_OBJECT':assert p.endswith('.o');changes.append(row)
 rows.append(row)
put('input-delta.json',dict(ordered_LOAD_count=len(loads),inputs=rows,changed=changes,expected_inputs=expected))
b,secs,syms,ph=readelf(paths['elf']);start=next(i for i,l in enumerate(lines) if 'Linker script and memory map' in l);kept=[];dropped=[];section=''
for i,line in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',line)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',line)
 if m:(kept if i>=start else dropped).append((section,int(m[1],16),int(m[2],16),m[3]))
byowner={};discarded_owner={}
for span in kept:byowner.setdefault(span[3],[]).append(span)
for span in dropped:discarded_owner.setdefault(span[3],[]).append(span)
reports=[]
for item in changes:
 _,os,_,_=readelf(Path(item['path']));spans=[]
 for section,addr,size,owner in byowner.get(item['path'],[]):
  if owner!=item['path'] or not size:continue
  s=os.get(section)
  if not s or not s[2]&4:continue
  assert size==s[5];assert any(p[0]==1 and p[1]&1 and p[3]<=addr and addr+size<=p[3]+p[5] for p in ph)
  spans.append(dict(section=section,address=hex(addr),bytes=size))
 allx={n for n,s in os.items() if s[2]&4 and s[5]};kx={x['section'] for x in spans};dx={n for n,addr,size,owner in discarded_owner.get(item['path'],[]) if size};assert allx<=kx|dx
 reports.append(dict(**item,linked_spans=spans,discarded=sorted(allx-kx)))
put('changed-input-binding.json',reports)
tail=(W/'scripts/t2041/binding_tail.py').read_text().replace("(O/'F1-runtime-ME1.nro')","Path(c['nro'])").replace("(O/'F1-runtime-ME1.elf')","Path(c['raw_elf'])")
exec(tail,dict(Path=Path,struct=struct,R=R,O=O,E=E,b=b,secs=secs,syms=syms,ph=ph,put=put,sha=sha,c=c))
for name in ['guards.py','relocations.py','data_relocations.py']:subprocess.run([sys.executable,str(Path(__file__).with_name(name)),'--config',sys.argv[sys.argv.index('--config')+1]],check=True)
subprocess.run([sys.executable,str(W/'scripts/t2440/bytes.py'),'--config',sys.argv[sys.argv.index('--config')+1]],check=True)
assert before=={k:sha(p) for k,p in paths.items()}
for row in rows:assert sha(row['path'])==row['sha256']
assert proofs=={p:sha(p) for p in proofs}
put('receipt.json',dict(task='T2440',status='PASS_FINAL_ISA_BINDING',NRO_sha256=before['nro'],dispatch_tls=tls,artifacts=before,object_receipts=proofs,inputs=len(rows),changed_inputs=len(changes),evidence={n:sha(E/n) for n in ['unrelocated-bytes.json','dispatch-tls.json','input-delta.json','changed-input-binding.json','resolved-relocations.json','resolved-data-relocations.json','guards.json','nro-elf-binding.json','segment-coverage.json','libgcc-final.json']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
