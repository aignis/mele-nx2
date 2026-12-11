from pathlib import Path
import sys,json,hashlib,subprocess,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2702';I=O/'isa';I.mkdir(exist_ok=True);sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c';elf,_,_,ph=read(O/'switch-nx2.elf');lines=(O/'switch.map').read_text().splitlines();start=next(i for i,l in enumerate(lines)if 'Linker script and memory map'in l);kept={};section=''
for i,l in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if m and i>=start and int(m[2],16)>0:kept[(m[3],section)]=(int(m[1],16),int(m[2],16))
archive=R/'out/t2698/libvideocore-full-t2698.a';members=json.loads((R/'out/t2698/archive.json').read_text())['members'];objects=[(O/'lift_overlay.o',str(O/'lift_overlay.o'))]
for x in members:
 if x['recompiled']:
  obj=I/x['name'];obj.write_bytes(subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(archive),x['name']]));assert sha(obj)==x['after'];objects.append((obj,str(archive)+'('+x['name']+')'))
rows=[]
for obj,key in objects:
 raw,ss,_,_=read(obj);patched=bytearray(raw);spans=[]
 for name,s in ss.items():
  if not s[2]&4 or not s[5]or (key,name)not in kept:continue
  addr,z=kept[(key,name)];assert z==s[5];p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5]);patched[s[4]:s[4]+z]=elf[p[2]+addr-p[3]:p[2]+addr-p[3]+z];spans.append(dict(section=name,address=addr,bytes=z))
 assert spans,key
 linked=I/(obj.name+'-linked.o');linked.write_bytes(patched)
 for file,label in [(obj,'input'),(linked,'linked')]:
  out=I/(obj.name+'-'+label+'.json');p=subprocess.run(['python3',str(audit),str(file),str(out)],capture_output=True,text=True);(I/(obj.name+'-'+label+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(file,p.stderr);result=json.loads(out.read_text());assert not result['prohibited']and not result['observed_sme_sve']
 rows.append(dict(object=key,sha256=sha(obj),linked_sha256=sha(linked),spans=spans));print('PASS',obj.name,len(spans),flush=True)
identity=json.loads((O/'identity.json').read_text());baseline=(R/'out/t2643/switch.map').read_text().splitlines();loads={l[5:].strip()for l in lines if l.startswith('LOAD ')};expected={l[5:].strip()for l in baseline if l.startswith('LOAD ')}
for old,new in identity['replacements'].items():expected.remove(old);expected.add(new)
assert loads==expected,(loads-expected,expected-loads)
for p,h in identity['selected']['switch'].items():assert sha(p)==h
assert [l.strip()for l in lines if 'linker stubs' in l or 'veneer' in l.lower()]==['LOAD linker stubs']
receipt=dict(task='T2702',status='PASS_INCREMENTAL_INPUT_AND_LINKED',objects=rows,changed_objects=len(objects),full_load_census_equal=True,forbidden=0,sme_sve=0,new_veneers=0,artifacts=json.loads((O/'verification.json').read_text())['artifacts'],limits='Changed objects and relocated executable sections; retained math/driver and input hashes inherited. Not physical renderer correctness.')
(I/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('ISA PASS',flush=True)
