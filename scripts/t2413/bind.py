"""Read-only final FP ISA binding; inherit T2399 object scans strictly by SHA256."""
from pathlib import Path
import sys,json,hashlib,struct,re,subprocess,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2409-fp';E=R/'out/t2413-fp-final-isa';B=R/'out/t2330-af';E.mkdir(exist_ok=True)
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read as readelf
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
def put(n,x):(E/n).write_text(json.dumps(x,indent=2)+'\n')
v=load(O/'verification.json');assert v['check_nro']=='PASS_STRUCTURAL' and 'RESULT: PASS' in (O/'check_nro.log').read_text()
artifacts={n:sha(O/n) for n in v['artifacts']};assert all(h==v['artifacts'][n]['sha256'] for n,h in artifacts.items())
parent=load(B/'isa-t2334.json');delta=B/'isa-evidence-t2334/input-delta.json';assert sha(delta)==parent['proof_sha256']['input-delta.json']
old={x['path']:x['sha256'] for x in load(delta)['inputs']};byname={}
for p in old:byname.setdefault(Path(p).name,[]).append(p)
auditpath=R/'out/t2399-fp-isa/verification.json';a=load(auditpath);assert sha(auditpath)==v['ISA_object_audit_sha256'];assert a['baseline_ISA_sha256']==sha(B/'isa-t2334.json')
cert={x['path']:x for x in a['changed_objects']};assert len(cert)==93
lines=(O/'switch.map').read_text().splitlines();loads=[l[5:].strip() for l in lines if l.startswith('LOAD ')];index=load(O/'link-index.json')['switch']['inputs'];assert set(index)<=set(loads)
rows=[];changes=[];matched=set()
for p in dict.fromkeys(loads):
 if p=='linker stubs':continue
 before=p if p in old else None
 if before is None:
  choices=byname.get(Path(p).name,[]);assert len(choices)==1,(p,choices);before=choices[0]
 matched.add(before);actual=sha(p);assert sha(before)==old[before]
 if p in index:assert actual==index[p]
 equal=actual==old[before];row=dict(path=p,sha256=actual,baseline=before,baseline_sha256=old[before],equal=equal)
 if not equal:
  if p in cert:
   c=cert[p];assert c['sha256']==actual and c['reference_sha256']==old[before];assert sha(c['audit_result'])==c['audit_result_sha256'];report=load(c['audit_result']);assert not report['prohibited'] and not report['observed_sme_sve'];row['ISA']='T2399 inherited by exact hash'
  else:
   assert p.endswith('.o'),'Changed archive requires member review'
   dest=E/(Path(p).name+'.isa.json');subprocess.run(['python3',str(R/'out/133-savedata-names-isa/audit.py'),p,str(dest)],check=True);report=load(dest);assert not report['prohibited'] and not report['observed_sme_sve'];row['ISA']='new additional input scan'
  changes.append(row)
 rows.append(row)
assert matched==set(old);assert set(cert)<=set(loads);assert len(rows)==len(old)
put('input-delta.json',dict(ordered_LOAD_count=len(loads),inputs=rows,changed=changes,extra_changed=len(changes)-93))
b,secs,syms,ph=readelf(O/'switch-nx2.elf');start=next(i for i,l in enumerate(lines) if 'Linker script and memory map' in l);kept=[];dropped=[];section=''
for i,line in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',line)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',line)
 if m:(kept if i>=start else dropped).append((section,int(m[1],16),int(m[2],16),m[3]))
reports=[]
for item in changes:
 _,os,_,_=readelf(Path(item['path']));spans=[]
 for section,addr,size,owner in kept:
  if owner!=item['path'] or not size:continue
  s=os.get(section)
  if not s or not s[2]&4:continue
  assert size==s[5];assert any(p[0]==1 and p[1]&1 and p[3]<=addr and addr+size<=p[3]+p[5] for p in ph)
  spans.append(dict(section=section,address=hex(addr),bytes=size))
 allx={n for n,s in os.items() if s[2]&4 and s[5]};kx={x['section'] for x in spans};dx={n for n,addr,size,owner in dropped if owner==item['path'] and size};assert allx<=kx|dx
 reports.append(dict(**item,linked_spans=spans,discarded=sorted(allx-kx)))
put('changed-input-binding.json',reports)
# Existing accepted segment/padding, ELF-to-NRO and exact libgcc patch proof.
tail=(W/'scripts/t2041/binding_tail.py').read_text().replace("(O/'F1-runtime-ME1.nro')","(O/'FP32-ME1.nro')").replace("(O/'F1-runtime-ME1.elf')","(O/'switch.elf')")
exec(tail,dict(Path=Path,struct=struct,R=R,O=O,E=E,b=b,secs=secs,syms=syms,ph=ph,put=put,sha=sha))
subprocess.run(['python3',str(Path(__file__).with_name('guards.py')),'--verification',str(O/'verification.json'),'--elf',str(O/'switch-nx2.elf'),'--nro',str(O/'FP32-ME1.nro')],check=True)
assert artifacts=={n:sha(O/n) for n in artifacts}
put('binding-summary.json',dict(task='T2413',status='FINAL_IDENTITIES_BINDING_GUARDS_PASS',artifacts=artifacts,LOAD_count=len(loads),unique_inputs=len(rows),changed=len(changes),additional_changed=len(changes)-93,reference_ISA_sha256=sha(B/'isa-t2334.json'),object_ISA_sha256=sha(auditpath),checks='Final relocation resolution audit follows separately',utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
print('PASS inventories, 93 inherited scans, executable spans, ELF/NRO, libgcc, guards')
