import json,hashlib,subprocess,re,sys,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from compare import parse,sha
from elf import read
R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3670/r5';O=R/'out/t3676';B=Path('/home/icasula/me1-build/t3677-isa');B.mkdir(parents=True,exist_ok=True)
def load(p):return json.loads(Path(p).read_text())
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def archive(path):
 data=path.read_bytes();assert data[:8]==b'!<arch>\n';pos=8;strings=b'';members={}
 while pos<len(data):
  header=data[pos:pos+60];assert len(header)==60 and header[58:]==b'`\n';size=int(header[48:58]);name=header[:16].decode().strip();payload=data[pos+60:pos+60+size];pos+=60+size+(size&1)
  if name=='//':strings=payload;continue
  if name in ['/','/SYM64/']:continue
  if name.startswith('/')and name[1:].isdigit():offset=int(name[1:]);name=strings[offset:strings.index(b'/\n',offset)].decode()
  else:name=name.rstrip('/')
  assert name not in members,('duplicate archive member',name);members[name]=payload
 return members
entry=load(C/'review-isa-inputs.json');expected='2dff0c9f01c040984b40d54c42e6135bd03616fe335887e7427ac601e713252d'
assert sha(entry['nro'])==entry['sha256']==expected;assert sha(entry['elf'])==entry['elf_sha256']
for f in entry['files']:assert sha(f['path'])==f['sha256'],f['path']
receipt_path=R/'out/t3669/receipt.json';assert sha(receipt_path)=='b7cdee20c1a214ef9f33ac4d5e1be83cfde8c80b2556caee205663ff35945573'
parent_receipt=load(receipt_path);assert parent_receipt['ISA']=='PASS'
parentpath=Path(parent_receipt['verdict']['path']);assert sha(parentpath)==parent_receipt['verdict']['sha256']
parent=load(parentpath);assert parent['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA'
assert sha(parent_receipt['nro'])==parent_receipt['sha256']
known={x['sha256']:x['input'] for x in parent['inherited']}
for item in parent['audited']:
 known[item['input_sha256']]=item['input']
 for key in ('input_proof','linked_proof'):
  proof=item[key]
  if proof:assert sha(proof['report'])==proof['sha256']
incremental=load(C/'incremental-review.json');changed=[x for x in incremental['units'] if not x['identical']];assert len(changed)==51
for x in changed:assert sha(x['object'])==x['sha256']
save('changed-objects.json',changed)
for p in entry['receipts']:assert sha(p['path'])==p['sha256'] and sha(p['object'])==p['object_sha256']
loads,rows=parse(C/'switch.map');binary,sections,_,ph=read(Path(entry['elf']));exsecs={n:s for n,s in sections.items() if s[2]&4 and s[5]};auditor=R/'out/133-savedata-names-isa/audit.py';assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
inputs={};hashes={}
for p in sorted(loads):
 h=sha(p);hashes[p]=h
 if Path(p).read_bytes()[:8]==b'!<arch>\n':
  for n,b in archive(Path(p)).items():inputs[p+'('+n+')']=b
 else:inputs[p]=Path(p).read_bytes()
selected={r['input'] for r in rows if r['input'] in inputs};inherited=[];audited=[];blockers=[];covered=[]
def isa(path,out):
 p=subprocess.run(['python3',str(auditor),str(path),str(out)],capture_output=True,text=True);out.with_suffix('.log').write_text(p.stdout+p.stderr)
 assert out.exists(),p.stderr
 r=load(out)
 if p.returncode or r['prohibited'] or r['observed_sme_sve']:blockers.append(dict(input=str(path),prohibited=r['prohibited'],sve_sme=r['observed_sme_sve']))
 return dict(report=str(out),sha256=sha(out),decoded_words=r['decoded_words'])
for full in sorted(selected):
 payload=inputs[full];h=hashlib.sha256(payload).hexdigest();spans=[r for r in rows if r['input']==full];used=[]
 # Read exact member sections; only map contributions belonging to executable output count.
 obj=B/'input.o';obj.write_bytes(payload);raw,ss,_,_=read(obj);patched=bytearray(raw)
 for span in spans:
  address,size=span['address'],span['bytes'];target=next((s for s in exsecs.values() if s[3]<=address and address+size<=s[3]+s[5]),None)
  if target is None:continue
  section=ss.get(span['section'])
  if section is None or not section[2]&4:continue
  assert size==section[5],(full,span,section)
  off=target[4]+address-target[3];patched[section[4]:section[4]+size]=binary[off:off+size];used.append(span);covered.append((address,address+size,full))
 if not used and h not in {x['sha256'] for x in changed}:continue
 if h in known:inherited.append(dict(input=full,sha256=h,baseline=known[h],spans=used));continue
 n=len(audited);inp=B/f'{n}-input.o';inp.write_bytes(payload);linked=B/f'{n}-linked.o';linked.write_bytes(patched)
 a=isa(inp,O/f'{n}-input.json');b=isa(linked,O/f'{n}-linked.json');audited.append(dict(input=full,input_sha256=h,input_proof=a,linked_proof=b,spans=used));print('AUDITED',n,full,flush=True)
for item in changed:
 if item['sha256'] in {x['input_sha256'] for x in audited}:continue
 assert item['sha256'] not in known,('changed build object already audited by hash',item['name'])
 n=len(audited);inp=B/f'{n}-input.o';inp.write_bytes(Path(item['object']).read_bytes());proof=isa(inp,O/f'{n}-input.json')
 audited.append(dict(input=item['object'],input_sha256=item['sha256'],input_proof=proof,linked_proof=None,spans=[],note='No retained executable contribution; input audited'))
assert {x['sha256'] for x in changed}=={x['input_sha256'] for x in audited}
# Account every executable byte. Unmapped padding is accepted only as zero or architectural NOP.
gaps=[]
for name,s in exsecs.items():
 start,end=s[3],s[3]+s[5];cursor=start
 for a,b,who in sorted(covered):
  if b<=start or a>=end:continue
  if a>cursor:gaps.append((cursor,a,name))
  cursor=max(cursor,b)
 if cursor<end:gaps.append((cursor,end,name))
gapresults=[]
for a,b,n in gaps:
 s=exsecs[n];data=binary[s[4]+a-s[3]:s[4]+b-s[3]];ok=not any(data) or len(data)%4==0 and all(data[i:i+4] in (b'\0'*4,bytes.fromhex('1f2003d5')) for i in range(0,len(data),4))
 gapresults.append(dict(address=a,bytes=b-a,section=n,padding_only=ok))
 if not ok:blockers.append(dict(unmapped_executable_span=[a,b,n],first_bytes=data[:32].hex()))
n=Path(entry['nro']).read_bytes();off,size=struct.unpack_from('<II',n,32);ex=[p for p in ph if p[0]==1 and p[1]&1];assert off==0 and len(ex)==1;p=ex[0];assert p[3]==0 and p[5]<=size and n[128:p[5]]==binary[p[2]+128:p[2]+p[5]]
for f in entry['files']:assert sha(f['path'])==f['sha256']
original=Path(C/'switch.elf').read_bytes();assert len(original)==len(binary)
patches=[dict(offset=i,before=original[i:i+4].hex(),after=binary[i:i+4].hex()) for i in range(0,len(binary),4) if original[i:i+4]!=binary[i:i+4]]
assert len(patches)==5 and all(p['after']=='1f2003d5' and p['before'] in ('21253bd5','aed03bd5','bfd01bd5') for p in patches)
waived=[]
for i,item in enumerate(audited):
 if not item['input'].endswith('/libgcc.a(unwind-dw2.o)'):continue
 a=load(item['input_proof']['report']);b=load(item['linked_proof']['report'])
 assert len(a['prohibited'])==2 and all('GCSPR_EL0' in line for fn,line in a['prohibited']) and not a['observed_sme_sve'] and not b['prohibited'] and not b['observed_sme_sve']
 waived=[x for x in blockers if x.get('input')==str(B/f'{i}-input.o')];assert len(waived)==1
 blockers=[x for x in blockers if x not in waived]
save('patch-proof.json',dict(patches=patches,waived_original_only=waived,reason='All original GCS reads removed in final relocated unwinder; final ELF has exactly five known substitutions to NOP'))
status='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA' if not blockers else 'BLOCKED'
r=dict(task='T3677',status=status,nro_sha256=expected,elf_sha256=sha(entry['elf']),manifest_sha256=sha(C/'review-isa-inputs.json'),parent_receipt=dict(path=str(receipt_path),sha256=sha(receipt_path)),parent_verdict=dict(path=str(parentpath),sha256=sha(parentpath)),input_hashes=hashes,inherited=inherited,audited=audited,blockers=blockers,executable_sections={n:dict(address=s[3],bytes=s[5]) for n,s in exsecs.items()},padding=gapresults,elf_nro_identical_executable_bytes=p[5]-128,limits=['ISA only; no graphics or global source provenance claim','Inherited relocation semantics accepted from parent; new contributions audited after relocation'])
save('verdict.json',r);save('receipt.json',dict(task='T3677',ISA='PASS' if not blockers else 'BLOCKED',nro=entry['nro'],sha256=expected,elf_sha256=r['elf_sha256'],verdict=dict(path=str(O/'verdict.json'),sha256=sha(O/'verdict.json')),manifest_sha256=r['manifest_sha256'],inherited_objects=len(inherited),audited_objects=len(audited),blockers=blockers));print(status,'inherited',len(inherited),'audited',len(audited),'gaps',len(gaps),'blockers',len(blockers),flush=True)
