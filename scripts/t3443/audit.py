from pathlib import Path
import json,subprocess,hashlib,sys,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3443';O.mkdir(exist_ok=True);C=R/'out/t3439';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(C/'T3439-N3.3-BLACKBOX-ME1.nro')=='8f68c2ed136abfc12a1d8c141966278418688b93d48794348d3caf6e1768e712'
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
d=json.loads((C/'link-selection.json').read_text());iso=json.loads((C/'isolation.json').read_text());archive=d['archive']['archive'];elf,_,_,ph=read(C/'switch-nx2.elf');lines=(C/'switch.map').read_text().splitlines();kept={};section='';start=next(i for i,l in enumerate(lines)if 'Linker script and memory map'in l)
for i,l in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if m and i>=start and int(m[2],16)>0:kept[(m[3],section)]=(int(m[1],16),int(m[2],16))
def scan(p,n):
 out=O/(n+'.json');x=subprocess.run(['python3',str(audit),str(p),str(out)],capture_output=True,text=True);(O/(n+'.log')).write_text(x.stdout+x.stderr);return json.loads(out.read_text())
rows=[]
for row in d['objects']:
 if row['member']not in iso['changed_archive_members']:continue
 obj=Path(row['path']);assert sha(obj)==row['sha256'];raw,ss,_,_=read(obj);patched=bytearray(raw);spans=[];key=archive+'('+row['member']+')'
 for name,s in ss.items():
  if not s[2]&4 or not s[5]or (key,name)not in kept:continue
  addr,z=kept[(key,name)];assert z==s[5];p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5]);patched[s[4]:s[4]+z]=elf[p[2]+addr-p[3]:p[2]+addr-p[3]+z];spans.append(dict(section=name,address=addr,bytes=z))
 assert spans,row['member']
 linked=O/(row['member']+'-linked.o');linked.write_bytes(patched)
 for p,label in [(obj,'input'),(linked,'linked')]:
  result=scan(p,row['member']+'-'+label);assert not result['prohibited']and not result['observed_sme_sve']
 rows.append(dict(member=row['member'],sha256=sha(obj),linked_sha256=sha(linked),spans=spans))
assert len(rows)==12
base=json.loads((R/'out/t2643/identity.json').read_text());retained=[]
for p,h in d['selected']['switch'].items():
 assert sha(p)==h
 if p!=archive:assert base['selected']['switch'][p]==h;retained.append(dict(path=p,sha256=h))
old=R/'out/t2181-f2/libvideocore-f2.a';members=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','t',archive],text=True).splitlines();reuse=[]
for m in members:
 if m in iso['changed_archive_members']:continue
 data=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',archive,m]);prior=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(old),m]);assert data==prior;reuse.append(dict(member=m,sha256=hashlib.sha256(data).hexdigest()))
# Full linked census closes any inherited historical coverage gap with the same tool.
full=scan(C/'switch-nx2.elf','full-final');prior=scan(R/'out/t2643/switch-nx2.elf','full-base')
def signature(xs):return sorted((f,re.sub(r'^\s*[0-9a-f]+:', '',l))for f,l in xs)
for key in ['prohibited','observed_sme_sve']:assert signature(full[key])==signature(prior[key]),key
receipt=dict(status='PASS_INCREMENTAL_WITH_FULL_LINKED_BASE_COMPARISON',nro_sha256=sha(C/'T3439-N3.3-BLACKBOX-ME1.nro'),elf_sha256=sha(C/'switch-nx2.elf'),selection_sha256=sha(C/'link-selection.json'),map_sha256=sha(C/'switch.map'),audit_sha256=sha(audit),changed=rows,retained_inputs=retained,retained_archive_members=reuse,prior_isa=dict(path='out/t2440-f4-final-isa/receipt.json',sha256=sha(R/'out/t2440-f4-final-isa/receipt.json')),coverage='Full final/base scan additionally covers inherited history; matched guarded baseline observations retained, not new instructions',full_final_counts={k:len(full[k])for k in ['prohibited','observed_sme_sve']})
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print(receipt['status'],len(rows),len(reuse))
