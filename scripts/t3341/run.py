from pathlib import Path
import sys,json,hashlib,subprocess,re
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t3199'));from compare import compare,sha,baseline
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3336';O=R/'out/t3341';B=Path('/tmp/me1-build/t3341');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
parent_sha='1a6e749b8c33ade1dce1d01306f27f3b1742c0f0239684cd18e59464abd6da35';auditor=R/'out/133-savedata-names-isa/audit.py';assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
import compare as comparator
parent_base=baseline();chain=[]
for task in ['t3219','t3233','t3265','t3290']:
 verdict=R/('out/'+task+'/verdict.json');parent=json.loads(verdict.read_text());assert parent['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA'
 for f in parent['artifacts']:assert sha(f['path'])==f['sha256'],('parent artifact changed',f['path'])
 dp=R/('out/'+task+'/delta.json');assert sha(dp)==parent['delta_sha256'];d=json.loads(dp.read_text())
 if chain:assert parent['parent_isa_verdict_sha256']==chain[-1]['verdict_sha256']
 for row in parent['audited']:
  for key in ['input_proof','linked_proof']:
   proof=row.get(key)
   if proof:assert sha(proof['report'])==proof['sha256']
 for p in d['removed']:parent_base.pop(p)
 for p in d['changed']:parent_base[p['input']]=p['after']
 chain.append(dict(task=task,verdict_sha256=sha(verdict),delta_sha256=sha(dp),nro_sha256=parent['nro_sha256']))
assert parent['nro_sha256']==parent_sha and len(parent_base)==d['candidate_inputs']
comparator.baseline=lambda:dict(parent_base)
prep=dict(task='T3341',status='REFERENCE_VERIFIED_WAITING_T3280',baseline=parent_base,chain=chain,parent_nro_sha256=parent_sha,auditor_sha256=sha(auditor))
(O/'preparation.json').write_text(json.dumps(prep,indent=2));print('REFERENCE PASS',len(parent_base),'inputs',flush=True)
if '--prepare' in sys.argv:sys.exit(0)
expected=sys.argv[1];assert expected=='40bf9dc9b0bbe563b872cf86b1dfacefd4a7fa8e7992734bec3e7a972193219b'
delivery=json.loads((C/'delivery.json').read_text());artifacts=delivery['files'];assert delivery['status']=='PASS_LINK_AND_CHECK_NRO_STRUCTURE'
for f in artifacts:assert sha(f['path'])==f['sha256']
nro=next(Path(f['path'])for f in artifacts if f['path'].endswith('.nro'));assert sha(nro)==expected;assert 'RESULT: PASS' in (C/'check_nro.log').read_text()
delta=compare(C/'switch.map');delta['parent_nro_sha256']=parent_sha;delta['parent_verdict_sha256']=sha(R/'out/t3290/verdict.json');(O/'delta.json').write_text(json.dumps(delta,indent=2));assert not delta['unmapped_changed'];print('DELTA',len(delta['changed']),'inputs',flush=True)
lines=(C/'switch.map').read_text().splitlines();stubs=[l.strip()for l in lines if 'linker stubs' in l or 'veneer' in l.lower()];assert stubs==['LOAD linker stubs'],stubs
binary,_,_,ph=read(C/'switch-nx2.elf');base=parent_base;AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
old_archive=R/'out/t3280/libvideocore-t3280.a';assert sha(old_archive)==base[str(old_archive)]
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
old_members=archive(old_archive);retained=[];audited=[];parent_input_proofs={r['input_sha256']:r['input_proof'] for r in parent['audited']};known_report=json.loads((R/'out/t3199/verification.json').read_text())
def isa(path,out):
 p=subprocess.run(['python3',str(auditor),str(path),str(out)],capture_output=True,text=True);out.with_suffix('.log').write_text(p.stdout+p.stderr);assert p.returncode==0,(path,p.stderr)
 result=json.loads(out.read_text());assert not result['prohibited']and not result['observed_sme_sve'],(path,result['prohibited'],result['observed_sme_sve']);return dict(report=str(out),sha256=sha(out),decoded_words=result['decoded_words'])
for item in delta['changed']:
 logical=item['input'];physical=Path(item['physical']);assert sha(physical)==item['after'];spans=[r for r in delta['relocated_contributions']if r['input']==logical or r['input'].startswith(logical+'(')];is_archive=physical.read_bytes()[:8]==b'!<arch>\n';members=archive(physical)if is_archive else None
 for full in sorted({s['input']for s in spans}):
  subset=[s for s in spans if s['input']==full];member=full[len(logical)+1:-1]if is_archive else physical.name;payload=members[member]if is_archive else physical.read_bytes();h=hashlib.sha256(payload).hexdigest()
  if is_archive and old_members.get(member)==payload:
   retained.append(dict(input=full,sha256=h,proof='Exact member bytes in T3280 archive accepted by T3290',baseline_archive_sha256=base[str(old_archive)],contributions=len(subset)));continue
  n=len(audited);source=B/f'{n}-input.o';source.write_bytes(payload)
  if h in parent_input_proofs:
   input_proof=parent_input_proofs[h];assert sha(input_proof['report'])==input_proof['sha256']
  elif h==known_report['sha256']:
   report=Path(known_report['object_isa_report']);input_proof=dict(report=str(report),sha256=sha(report),reused_from='T3199 verification.json',verification_sha256=sha(R/'out/t3199/verification.json'));r=json.loads(report.read_text());assert not r['prohibited']and not r['observed_sme_sve']
  else:
   cache=json.loads((R/'out/t3331/input-cache.json').read_text())
   if h in cache:
    q=cache[h];assert sha(q['report'])==q['report_sha256'];assert q['auditor_sha256']==sha(auditor)
    r=json.loads(Path(q['report']).read_text());assert not r['prohibited']and not r['observed_sme_sve']
    input_proof=dict(report=q['report'],sha256=q['report_sha256'],decoded_words=q['decoded_words'],reused_from='T3331/T3335 exact SHA256 cache')
   else:input_proof=isa(source,O/f'{n}-input.json')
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
snapshot_consumers=[dict(input=r['input'],sha256=r['input_sha256'],spans=len(r['spans']))for r in audited if any(r['input'].endswith(k)for k in ['(backend.cpp.o)','texture_cache.cpp.o)','(t8_diag_switches.cpp.o)'])]
(O/'snapshots-consumers.json').write_text(json.dumps(snapshot_consumers,indent=2));# Snapshots layout is unchanged relative to T3290; no layout-specific gate repeated.
for f in artifacts:assert sha(f['path'])==f['sha256'],'artifact changed during audit'
for item in delta['changed']:assert sha(item['physical'])==item['after']
heap_paths=[p for p in (comparator.parse(C/'switch.map')[0])if p.endswith('/lift_heap.o')];assert len(heap_paths)==1
heap=heap_paths[0];heap_coverage='PARTIAL_LOCK_OLD_HEAP'
if heap==str(R/'out/t3226-build/lift_heap.o'):
 verifier=W/'scripts/t3226/verify_elf.py';result=subprocess.run(['python3',str(verifier),str(C/'switch-nx2.elf'),str(C/'switch.map'),str(O/'heap-linked-check.json')],capture_output=True,text=True);(O/'heap-check.log').write_text(result.stdout+result.stderr);assert result.returncode==0,result.stderr;heap_coverage='PASS_T3226_LINKED_HEAP_LOCK_CALLS'
result=dict(reference_chain=chain,task='T3341',status='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA',nro_sha256=expected,snapshots_consumers=snapshot_consumers,heap_object=heap,heap_lock_coverage=heap_coverage,artifacts=artifacts,check_nro_sha256=sha(C/'check_nro.log'),parent_nro_sha256=parent_sha,parent_isa_verdict_sha256=sha(R/'out/t3290/verdict.json'),delta_sha256=sha(O/'delta.json'),auditor_sha256=sha(auditor),changed_inputs=len(delta['changed']),removed_inputs=delta['removed'],unchanged_loads=delta['candidate_inputs']-len(delta['changed']),audited=audited,retained_archive_members=retained,linker_stubs=stubs,limits=['Unchanged LOADs and exact inherited archive members reuse the accepted 1a6e749b/T3290 boundary, not new source provenance.','Changed objects/members audited at input and after replacing retained executable sections with linked ELF bytes; data and discarded sections are not linked execution claims.','PARTIAL_DIAGNOSTIC provenance remains; this ISA gate does not attest physical performance, full session or all-source provenance.'])
(O/'verdict.json').write_text(json.dumps(result,indent=2));p=W/'metadata/tasks/T3341/receipt.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(dict(task='T3341',status=result['status'],nro_sha256=expected,heap_object=heap,heap_lock_coverage=heap_coverage,verdict='out/t3341/verdict.json',verdict_sha256=sha(O/'verdict.json'),changed_inputs=result['changed_inputs'],audited_objects_members=len(audited),retained_archive_members=len(retained),unchanged_loads=result['unchanged_loads'],artifacts=artifacts,limits=result['limits']),indent=2));print('FINAL PASS',len(audited),'audited',len(retained),'inherited',flush=True)
