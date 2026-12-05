"""Audit diagnostic input, linked sections, wrapped mutex calls and ELF/NRO binding."""
from pathlib import Path
import sys,json,hashlib,subprocess,struct,re
W=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(W/'scripts/t3199'));import compare as cmp
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
R=Path('/mnt/v/masseffect/me1-sw2');label='MUTEX';C=R/'out/t3591';O=R/'out/t3594';O.mkdir(parents=True,exist_ok=True)
B=Path('/tmp/me1-build/t3594');B.mkdir(parents=True,exist_ok=True);sha=cmp.sha
obj=R/'out/t3567/lift_mutex_failure.o';assert sha(obj)=='67fdafa8a47713af3f5adca818bd6298142f08eda8927cdc7942c24364f8e8d8'
audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
manifest=C/'review-isa-inputs.json';entry=json.loads(manifest.read_text());entry['review_ISA_artifacts']=entry['files'];entry['nro']=str(C/'T3591-BLACKBOX-MUTEX-ME1.nro');entry['sha256']='43698ca648fbc8d4f02045452577add26802d2f18c518694b145a811123fb5a9'
# T3591 finalize enumerated its prior manifest. Preserve evidence and exclude only stale self-hash.
(O/'original-review-isa-inputs.json').write_bytes(manifest.read_bytes())
self_entries=[f for f in entry['files'] if Path(f['path'])==manifest]
assert len(self_entries)==1
entry['files']=[f for f in entry['files'] if Path(f['path'])!=manifest]
entry['review_ISA_artifacts']=entry['files']
def windows(path):return Path(path)
for f in entry['files']:assert sha(f['path'])==f['sha256'],f
base_root=R/'out/t3557/BLACKBOX';vp=R/'out/t3564/BLACKBOX/verdict.json';parent=json.loads(vp.read_text());assert parent['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA' and parent['nro_sha256']=='44072a5130d2fcbd34f6ceef544f91f3b228e3ccced339840d50ba8752e55e2d'
assert sha(base_root/'switch-nx2.elf')==parent['elf_sha256']
assert sha(next(base_root.glob('*.nro')))==parent['nro_sha256']
for proof in parent['proofs']:assert sha(proof['report'])==proof['sha256']
base=json.loads((R/'out/t3265/preparation.json').read_text())['baseline']
for task in ['t3265','t3495','t3564/BLACKBOX']:
 root=R/'out'/task;ver=json.loads((root/'verdict.json').read_text());dp=root/'delta.json';assert sha(dp)==ver['delta_sha256'];delta=json.loads(dp.read_text())
 for path in delta['removed']:base.pop(path)
 for row in delta['changed']:base[row['input']]=row['after']
assert cmp.parse(base_root/'switch.map')[0]==set(base)
assert sha(base_root/'switch.map')==json.loads((R/'out/t3564/BLACKBOX/delta.json').read_text())['map_sha256']
chain=[dict(task='T3564/BLACKBOX',verdict_sha256=sha(vp),nro_sha256=parent['nro_sha256'])]
cmp.baseline=lambda:dict(base)
d=cmp.compare(C/'switch.map');(O/'delta.json').write_text(json.dumps(d,indent=2));assert len(d['changed'])==1 and d['changed'][0]['input']==str(obj) and d['removed']==[] and not d['unmapped_changed']
assert 'RESULT: PASS' in (C/'check_nro.log').read_text()
lines=(C/'switch.map').read_text().splitlines();stubs=[l.strip()for l in lines if 'linker stubs' in l or 'veneer' in l.lower()];assert stubs==['LOAD linker stubs']
raw,sections,_,_=read(obj);elf,_,_,ph=read(C/'switch-nx2.elf');patched=bytearray(raw);used=[]
for span in d['relocated_contributions']:
 s=sections.get(span['section'])
 if s is None:assert not span['section'].startswith(('.text','.init','.fini'));continue
 if not s[2]&4:continue
 addr,z=span['address'],span['bytes'];assert z==s[5]
 p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5])
 patched[s[4]:s[4]+z]=elf[p[2]+addr-p[3]:p[2]+addr-p[3]+z];used.append(span)
assert used;linked=B/'overlay-linked.o';linked.write_bytes(patched)
mutex_parent=json.loads((R/'out/t3576/verdict.json').read_text())
assert mutex_parent['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA'
assert mutex_parent['diagnostic_object_sha256']==sha(obj)
for proof in mutex_parent['proofs']:assert sha(proof['report'])==proof['sha256']
chain.append(dict(task='T3576',commit='6202f79e',verdict_sha256=sha(R/'out/t3576/verdict.json'),diagnostic_object_sha256=sha(obj)))
proofs=[]
for path,name in [(obj,'input'),(linked,'linked')]:
 out=O/(name+'.json');p=subprocess.run(['python3',str(audit),str(path),str(out)],capture_output=True,text=True);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0
 r=json.loads(out.read_text());assert not r['prohibited']and not r['observed_sme_sve'];proofs.append(dict(report=str(out),sha256=sha(out),decoded_words=r['decoded_words']))
n=Path(entry['nro']).read_bytes();assert hashlib.sha256(n).hexdigest()==entry['sha256'];off,size=struct.unpack_from('<II',n,32);ex=[p for p in ph if p[0]==1 and p[1]&1];assert off==0 and len(ex)==1
p=ex[0];assert p[3]==0 and p[5]<=size and n[128:p[5]]==elf[p[2]+128:p[2]+p[5]]
for f in entry['review_ISA_artifacts']:assert sha(windows(f['path']))==f['sha256']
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
  name='__wrap_svcArbitrateLock' if old_target==old_symbols['svcArbitrateLock'][3] else '__wrap_svcBreak'
  assert new_target==symbols[name][3],(name,hex(new_target))
  calls.append(dict(address=ca,target=new_target,symbol=name))
 else:assert bword==cword
assert sorted(c['symbol']for c in calls)==['__wrap_svcArbitrateLock','__wrap_svcBreak']
wt,ww=dis(C/'switch-nx2.elf','__wrap_svcArbitrateLock');real=symbols['svcArbitrateLock'][3]
assert any(word&0xfc000000==0x94000000 and bl_target(addr,word)==real for addr,word in ww)
(O/'mutex-call-edges.txt').write_text(bt+'\n'+ct+'\n'+wt)
call_proof=dict(mutex_instructions=50,identical_except_BL=True,calls=calls,wrapper_calls_real_svc=True,disassembly_sha256=sha(O/'mutex-call-edges.txt'))
(O/'mutex-call-edges.json').write_text(json.dumps(call_proof,indent=2))
r=dict(manifest_self_reference_excluded=self_entries,manifest_defect='Stale self-hash only; all other final inputs verified; candidate untouched',task='T3594',variant=label,status='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA',nro_sha256=entry['sha256'],parent_chain=chain,manifest_sha256=sha(manifest),elf_sha256=sha(C/'switch-nx2.elf'),delta_sha256=sha(O/'delta.json'),diagnostic_object_sha256=sha(obj),proofs=proofs,linked_spans=used,unchanged_inputs=d['candidate_inputs']-1,elf_nro_identical_executable_bytes=p[5]-128,new_veneers=0,mutex_call_edges=call_proof,limits=['Inherited ISA reused only for exact input hashes against accepted base census.','First 128 NRO header bytes and trailing alignment excluded from payload comparison.','No physical performance, crash resolution, ASC synchronization or full provenance claim.'])
(O/'verdict.json').write_text(json.dumps(r,indent=2));print(label,'PASS',len(used),'linked executable spans',r['unchanged_inputs'],'unchanged inputs',flush=True)
