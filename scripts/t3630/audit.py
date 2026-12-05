from pathlib import Path
import sys,json,hashlib,subprocess,re,struct
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3619';O=R/'out/t3630';B=Path('/home/icasula/me1-build/t3630-isa');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(W/'scripts/t3199'));import compare as comparator
from compare import sha,compare
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
def load(p):return json.loads(Path(p).read_text())
parent_path=R/'out/t3618/verdict.json'
assert sha(parent_path)=='58fc67fb4de91f29e21c52b8b488c8d86e2864c4c17e171326269f28dcd2d2a9'
parent=load(parent_path);assert parent['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA'
base_root=R/'out/t3613/RESTORED'
assert sha(base_root/'switch-nx2.elf')==parent['elf_sha256']
assert sha(R/'out/t3618/delta.json')==parent['delta_sha256']
for item in parent['audited']:
 for key in ('input_proof','linked_proof'):
  proof=item[key]
  if proof:assert sha(proof['report'])==proof['sha256']
base=dict(parent['unchanged_input_hashes'])
for item in load(R/'out/t3618/delta.json')['changed']:base[item['input']]=item['after']
loads,_=comparator.parse(base_root/'switch.map');assert loads==set(base)
for p,h in base.items():assert sha(p)==h
comparator.baseline=lambda:dict(base)
manifest=C/'review-isa-inputs.json';entry=load(manifest)
for f in entry['files']:assert sha(f['path'])==f['sha256']
expected='60af5f78e93a05b709ae733bb102b13519fcaa948e8502048f4c1f481a145e9d';nro=Path(entry['nro']);assert sha(nro)==expected
auditor=R/'out/133-savedata-names-isa/audit.py';assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
delta=compare(C/'switch.map');(O/'delta.json').write_text(json.dumps(delta,indent=2));assert not delta['unmapped_changed'];print('DELTA',len(delta['changed']),len(delta['removed']),flush=True)
lines=(C/'switch.map').read_text().splitlines();stubs=[l.strip()for l in lines if 'linker stubs' in l or 'veneer' in l.lower()];assert stubs==['LOAD linker stubs']
binary,_,_,ph=read(C/'switch-nx2.elf');elf=binary;old_archive=R/'out/t3602/libvideocore-t3602.a'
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
old_members=archive(old_archive);retained=[];audited=[]
def isa(path,out):
 p=subprocess.run(['python3',str(auditor),str(path),str(out)],capture_output=True,text=True);out.with_suffix('.log').write_text(p.stdout+p.stderr);assert p.returncode==0,(path,p.stderr)
 result=json.loads(out.read_text());assert not result['prohibited']and not result['observed_sme_sve'],(path,result['prohibited'],result['observed_sme_sve']);return dict(report=str(out),sha256=sha(out),decoded_words=result['decoded_words'])
for item in delta['changed']:
 logical=item['input'];physical=Path(item['physical']);assert sha(physical)==item['after'];spans=[r for r in delta['relocated_contributions']if r['input']==logical or r['input'].startswith(logical+'(')];is_archive=physical.read_bytes()[:8]==b'!<arch>\n';members=archive(physical)if is_archive else None
 for full in sorted({s['input']for s in spans}):
  subset=[s for s in spans if s['input']==full];member=full[len(logical)+1:-1]if is_archive else physical.name;payload=members[member]if is_archive else physical.read_bytes();h=hashlib.sha256(payload).hexdigest()
  if is_archive and old_members.get(member)==payload:
   retained.append(dict(input=full,sha256=h,proof='Exact member bytes in T3618 accepted control archive',baseline_archive_sha256=base[str(old_archive)],contributions=len(subset)));continue
  n=len(audited);source=B/f'{n}-input.o';source.write_bytes(payload)
  input_proof=isa(source,O/f'{n}-input.json')
  raw,sections,_,_=read(source);patched=bytearray(raw);used=[]
  for span in subset:
   section=sections.get(span['section'])
   if section is None:assert not span['section'].startswith(('.text','.init','.fini')),span;continue
   if not section[2]&4:continue
   address,size=span['address'],span['bytes'];assert size==section[5],(full,span,section)
   segment=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=address and address+size<=p[3]+p[5])
   code=binary[segment[2]+address-segment[3]:segment[2]+address-segment[3]+size];assert len(code)==size;patched[section[4]:section[4]+size]=code;used.append(span)
  linked=B/f'{n}-linked.o';linked.write_bytes(patched);linked_proof=isa(linked,O/f'{n}-linked.json')if used else None
  audited.append(dict(input=full,input_sha256=h,input_proof=input_proof,linked_proof=linked_proof,spans=used,linked_container_sha256=sha(linked)));print('PASS',n,member,'exec_spans',len(used),flush=True)
# Independently verify the retained mutex instruction stream and changed call edges.
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
def dis(path,symbol):
 text=subprocess.check_output([objdump,'-d','--disassemble='+symbol,str(path)],text=True)
 words=[]
 for line in text.splitlines():
  m=re.match(r'\s*([0-9a-f]+):\s+([0-9a-f]{8})\s',line)
  if m:words.append((int(m[1],16),int(m[2],16)))
 assert words,(path,symbol)
 return text,words
bt,bw=dis(base_root/'switch-nx2.elf','mutexLock');ct,cw=dis(C/'switch-nx2.elf','mutexLock');assert len(bw)==len(cw)==50
_,_,symbols,_=read(C/'switch-nx2.elf');_,_,old_symbols,_=read(base_root/'switch-nx2.elf')
def bl_target(addr,word):
 immediate=word&0x3ffffff
 if immediate&(1<<25):immediate-=1<<26
 return addr+immediate*4
calls=[]
for (ba,bword),(ca,cword) in zip(bw,cw):
 if bword&0xfc000000==0x94000000:
  assert cword&0xfc000000==0x94000000
  old_target=bl_target(ba,bword);new_target=bl_target(ca,cword)
  name='__wrap_svcArbitrateLock' if old_target==old_symbols['__wrap_svcArbitrateLock'][3] else '__wrap_svcBreak'
  assert new_target==symbols[name][3],(name,hex(new_target))
  calls.append(dict(address=ca,target=new_target,symbol=name))
 else:assert bword==cword
assert sorted(c['symbol']for c in calls)==['__wrap_svcArbitrateLock','__wrap_svcBreak']
wt,ww=dis(C/'switch-nx2.elf','__wrap_svcArbitrateLock');real=symbols['svcArbitrateLock'][3]
assert any(word&0xfc000000==0x94000000 and bl_target(addr,word)==real for addr,word in ww)
break_text,break_words=dis(C/'switch-nx2.elf','__wrap_svcBreak')
assert any(word&0xfc000000 in (0x94000000,0x14000000) and bl_target(addr,word)==symbols['svcBreak'][3] for addr,word in break_words)
svc_text,svc_words=dis(C/'switch-nx2.elf','svcArbitrateLock');break_svc_text,break_svc_words=dis(C/'switch-nx2.elf','svcBreak')
assert any(word==0xd4000341 for addr,word in svc_words) # SVC 0x1a
assert any(word==0xd40004c1 for addr,word in break_svc_words) # SVC 0x26
(O/'mutex-call-edges.txt').write_text(bt+'\n'+ct+'\n'+wt+'\n'+break_text+'\n'+svc_text+'\n'+break_svc_text)
call_proof=dict(mutex_instructions=50,identical_except_BL=True,calls=calls,wrapper_calls_real_svc=True,break_wrapper_branches_to_real_svc=True,real_svc_numbers=[26,38],disassembly_sha256=sha(O/'mutex-call-edges.txt'))
(O/'mutex-call-edges.json').write_text(json.dumps(call_proof,indent=2))
on=[p for p in comparator.parse(C/'switch.map')[0] if p.endswith('lift_async_present_on.o')]
assert len(on)==1 and sha(on[0])=='37e267fa0dc7c429e08cedb0b23b1188501c33fc534b185f1ff6c553af209e1c'
assert not any(p.endswith('lift_async_present_off.o') for p in comparator.parse(C/'switch.map')[0])
on_text,on_words=dis(C/'switch-nx2.elf','lift_async_present_enabled')
assert [w for a,w in on_words]==[0x52800020,0xd65f03c0],on_text
(O/'experimental-on.txt').write_text(on_text)
n=nro.read_bytes();off,size=struct.unpack_from('<II',n,32);ex=[p for p in ph if p[0]==1 and p[1]&1];assert off==0 and len(ex)==1
p=ex[0];assert p[3]==0 and p[5]<=size and n[128:p[5]]==binary[p[2]+128:p[2]+p[5]]
for f in entry['files']:assert sha(f['path'])==f['sha256']
r=dict(task='T3630',variant='ASYNC_ON',status='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA',nro_sha256=expected,bytes=nro.stat().st_size,parent_verdict_sha256=sha(parent_path),elf_sha256=sha(C/'switch-nx2.elf'),delta_sha256=sha(O/'delta.json'),manifest_sha256=sha(manifest),unchanged_input_hashes={p:h for p,h in base.items() if p in loads and p not in {i['input'] for i in delta['changed']}},audited=audited,retained_archive_members=retained,unchanged_inputs=delta['candidate_inputs']-len(delta['changed']),new_veneers=0,experimental_on=True,experimental_on_proof_sha256=sha(O/'experimental-on.txt'),mutex_call_edges=call_proof,elf_nro_identical_executable_bytes=p[5]-128,limits=['Inherited ISA reused by exact input/member hashes; no global source provenance or physical claim','NRO header first128 bytes and trailing alignment excluded'])
(O/'verdict.json').write_text(json.dumps(r,indent=2)+'\n');print('ASYNC ISA PASS',len(audited),'audited',len(retained),'inherited members',flush=True)
receipt=dict(task='T3630',variant='ASYNC_ON',nro=str(nro),sha256=expected,bytes=nro.stat().st_size,ISA='PASS',review='PENDING',delivery_enabled=False,FTP=False,verdict=dict(path=str(O/'verdict.json'),sha256=sha(O/'verdict.json')),linked_contract=dict(path=str(C/'linked-contract.json'),sha256=sha(C/'linked-contract.json')),manifest=dict(path=str(manifest),sha256=sha(manifest)),configuration='T3619/T3620 experimental ON; integration 51c676df; mutex Result and abort preserved')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
