"""Audit only T2760 frozen changed inputs and final linked executable bytes."""
from pathlib import Path
import sys,json,hashlib,subprocess,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2760';I=O/'isa';I.mkdir(exist_ok=True);sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
assert (O/'verification.json').exists(),'T2760 not finished'
identity=json.loads((O/'identity.json').read_text());assert identity['composition_pin']=='ed998905c36d247f1493672285308a901796c195';assert identity['source_commit']=='4f24f9fb271aae7539153882e0a60f7cb537c613'
elf,_,_,ph=read(O/'switch-nx2.elf');lines=(O/'switch.map').read_text().splitlines();start=next(i for i,l in enumerate(lines)if 'Linker script and memory map'in l);kept={};section=''
for i,l in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if m and i>=start and int(m[2],16)>0:kept[(m[3],section)]=(int(m[1],16),int(m[2],16))
rows=[];archive=O/'libvideocore-t2760.a';AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
members=subprocess.check_output([AR,'t',str(archive)],text=True).splitlines();assert len(members)==len(set(members))==187 and 'r0v3_capture.o'not in members
for row in identity['frozen']:
 obj=Path(row['path']);assert sha(obj)==row['sha256'];assert sha(row['receipt_path'])==row['receipt_sha256'];key=str(obj)
 if obj.name!='r0v3_capture.o':
  member=subprocess.check_output([AR,'p',str(archive),obj.name]);assert hashlib.sha256(member).hexdigest()==sha(obj);key=str(archive)+'('+obj.name+')'
 raw,ss,_,_=read(obj);patched=bytearray(raw);spans=[]
 for name,s in ss.items():
  if not s[2]&4 or not s[5]or (key,name)not in kept:continue
  addr,z=kept[(key,name)];assert z==s[5],(key,name,z,s[5]);p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5]);patched[s[4]:s[4]+z]=elf[p[2]+addr-p[3]:p[2]+addr-p[3]+z];spans.append(dict(section=name,address=addr,bytes=z))
 assert spans,key
 linked=I/(obj.name+'-linked.o');linked.write_bytes(patched)
 for file,label in [(obj,'input'),(linked,'linked')]:
  out=I/(obj.name+'-'+label+'.json');p=subprocess.run(['python3',str(audit),str(file),str(out)],capture_output=True,text=True);(I/(obj.name+'-'+label+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(file,p.stderr);result=json.loads(out.read_text());assert not result['prohibited']and not result['observed_sme_sve'],file
 rows.append(dict(object=key,sha256=sha(obj),linked_sha256=sha(linked),spans=spans));print('PASS',obj.name,len(spans),flush=True)
loads={l[5:].strip()for l in lines if l.startswith('LOAD ')}
for p,h in identity['selected'].items():assert sha(p)==h and p in loads,p
veneers=[l.strip()for l in lines if 'linker stubs' in l or 'veneer' in l.lower()];assert veneers==['LOAD linker stubs'],veneers
receipt=dict(task='T2760',composition_pin=identity['composition_pin'],source_commit=identity['source_commit'],status='PASS_INCREMENTAL_INPUT_AND_LINKED',objects=rows,changed_objects=len(rows),selected_hashes_and_loads_verified=True,archive_member_count=len(members),collector_direct=True,forbidden=0,sme_sve=0,new_veneers=0,artifacts=json.loads((O/'verification.json').read_text())['artifacts'],auditor_sha256=sha(audit),limits='Three changed frozen inputs and final relocated executable sections only; inherited code not re-audited. No physical correctness or full provenance claim.')
(I/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('ISA PASS',flush=True)
