"""Audit diagnostic input, linked sections, wrapped mutex calls and ELF/NRO binding."""
from pathlib import Path
import sys,json,hashlib,subprocess,struct,re
W=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(W/'scripts/t3199'));import compare as cmp
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
R=Path('/mnt/v/masseffect/me1-sw2');label='CP';C=R/'out/t3597';O=R/'out/t3599';O.mkdir(parents=True,exist_ok=True)
B=Path('/tmp/me1-build/t3599');B.mkdir(parents=True,exist_ok=True);sha=cmp.sha
audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
manifest=C/'review-isa-inputs.json';entry=json.loads(manifest.read_text());delivery=json.loads((C/'delivery.json').read_text());entry.update(nro=delivery['nro'],sha256=delivery['sha256']);entry['review_ISA_artifacts']=entry['files']
assert entry['sha256']=='72951d9a747cff27cf7de5e93616888f827370821ac8265adef0fd6015e4f1ba'
for f in entry['files']:assert sha(f['path'])==f['sha256'],f
base_root=R/'out/t3573'
chain=[]
for task in ['t3571','t3495','t3576']:
 vp=R/'out'/task/'verdict.json';v=json.loads(vp.read_text());assert v['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA'
 dp=vp.parent/'delta.json';assert sha(dp)==v['delta_sha256']
 for proof in v.get('proofs',[]):assert sha(proof['report'])==proof['sha256']
 chain.append(dict(task=task,verdict_sha256=sha(vp),delta_sha256=sha(dp)))
# Exact CP accepted census, then reuse the independently audited Blackbox and mutex inputs.
base=json.loads((R/'out/t3457/link-selection.json').read_text())['selected']['switch'];loads,_=cmp.parse(R/'out/t3457/switch.map');frozen=cmp.baseline()
for path in loads-set(base):base[path]=frozen[path]
parent=json.loads((R/'out/t3461/receipt.json').read_text());assert parent['status']=='PASS_INCREMENTAL_WITH_FULL_LINKED_BASE_COMPARISON'
for name,key in [('switch-nx2.elf','elf_sha256'),('switch.map','map_sha256'),('link-selection.json','selection_sha256')]:assert sha(R/'out/t3457'/name)==parent[key]
for row in parent['retained_inputs']:assert base[row['path']]==row['sha256']
for row in parent['changed']:assert row['sha256'] in [h for path,h in base.items()if Path(path).name==row['member']]
for task in ['t3495']:
 accepted=json.loads((R/'out'/task/'verdict.json').read_text())
 for artifact in accepted.get('artifacts',[]):assert sha(artifact['path'])==artifact['sha256']

dp=json.loads((R/'out/t3571/delta.json').read_text())
for path in dp['removed']:base.pop(path)
for row in dp['changed']:base[row['input']]=row['after']
assert sha(R/'out/t3569/CP/switch-nx2.elf')==json.loads((R/'out/t3571/verdict.json').read_text())['elf_sha256']
archive=json.loads((R/'out/t3495/delta.json').read_text())['changed'][0];assert sha(archive['input'])==archive['after']
old=[p for p in base if 'libvideocore-' in p];assert len(old)==1;base.pop(old[0]);base[archive['input']]=archive['after']
mutex=json.loads((R/'out/t3576/delta.json').read_text())['changed'][0];assert sha(mutex['input'])==mutex['after'];base[mutex['input']]=mutex['after']
cmp.baseline=lambda:dict(base)
d=cmp.compare(C/'switch.map');(O/'delta.json').write_text(json.dumps(d,indent=2));assert len(d['changed'])==5 and len(d['removed'])==5 and not d['unmapped_changed']
objects=[Path(x['input'])for x in d['changed']];assert {p.name for p in objects}=={'r0v3_capture.o','t3018_profile.o','lift_capture_exit.o','lift_session.o','lift_capture_context.o'}
assert 'RESULT: PASS' in (C/'check_nro.log').read_text()
lines=(C/'switch.map').read_text().splitlines();stubs=[l.strip()for l in lines if 'linker stubs' in l or 'veneer' in l.lower()];assert stubs==['LOAD linker stubs']
elf,_,_,ph=read(C/'switch-nx2.elf');proofs=[];used=[]
for obj in objects:
 raw,sections,_,_=read(obj);patched=bytearray(raw);spans=[]
 for span in d['relocated_contributions']:
  if span['input']!=str(obj):continue
  section=sections.get(span['section'])
  if section is None:assert not span['section'].startswith(('.text','.init','.fini'));continue
  if not section[2]&4:continue
  addr,z=span['address'],span['bytes'];assert z==section[5]
  segment=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5])
  patched[section[4]:section[4]+z]=elf[segment[2]+addr-segment[3]:segment[2]+addr-segment[3]+z];spans.append(span)
 assert spans;used+=spans;linked=B/(obj.name+'-linked.o');linked.write_bytes(patched)
 for path,name in [(obj,'input'),(linked,'linked')]:
  out=O/(obj.name+'-'+name+'.json');p=subprocess.run(['python3',str(audit),str(path),str(out)],capture_output=True,text=True);(O/(obj.name+'-'+name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0
  r=json.loads(out.read_text());assert not r['prohibited']and not r['observed_sme_sve'];proofs.append(dict(report=str(out),sha256=sha(out),decoded_words=r['decoded_words']))
n=Path(entry['nro']).read_bytes();assert hashlib.sha256(n).hexdigest()==entry['sha256'];off,size=struct.unpack_from('<II',n,32);ex=[p for p in ph if p[0]==1 and p[1]&1];assert off==0 and len(ex)==1
p=ex[0];assert p[3]==0 and p[5]<=size and n[128:p[5]]==elf[p[2]+128:p[2]+p[5]]
for f in entry['review_ISA_artifacts']:assert sha(f['path'])==f['sha256']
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
r=dict(task='T3599',variant=label,status='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA',nro_sha256=entry['sha256'],parent_chain=chain,manifest_sha256=sha(manifest),elf_sha256=sha(C/'switch-nx2.elf'),delta_sha256=sha(O/'delta.json'),changed_objects={str(p):sha(p)for p in objects},proofs=proofs,linked_spans=used,unchanged_inputs=d['candidate_inputs']-5,elf_nro_identical_executable_bytes=p[5]-128,new_veneers=0,mutex_call_edges=call_proof,limits=['Inherited ISA reused only for exact input hashes against accepted base census.','First 128 NRO header bytes and trailing alignment excluded from payload comparison.','No physical performance, crash resolution, ASC synchronization or full provenance claim.'])
(O/'verdict.json').write_text(json.dumps(r,indent=2));print(label,'PASS',len(used),'linked executable spans',r['unchanged_inputs'],'unchanged inputs',flush=True)
