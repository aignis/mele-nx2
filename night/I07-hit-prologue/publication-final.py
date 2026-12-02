from pathlib import Path
import json,struct,hashlib,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=Path(__file__).resolve().parent;P=R/'out/night-20261201/I06-packed-cache'
rd=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns)
v=rd(O/'verification.json');s=rd(O/'startup-dossier.json');b,ss,y,ph=ns['read'](R/v['artifacts']['elf_final']['path']);pb,ps,py,pph=ns['read'](R/v['parent']['elf_final']['path'])
def at(data,secs,a,n):
 for z in secs.values():
  if z[1]!=8 and z[3]<=a and a+n<=z[3]+z[5]:return data[z[4]+a-z[3]:z[4]+a-z[3]+n]
 raise ValueError(hex(a))
def code(data,secs,sy,n):
 size=sy[n][4] or min(q[3]-sy[n][3] for q in sy.values() if q[3]>sy[n][3])
 return at(data,secs,sy[n][3],size)
# Full loader routine equality except CALL immediate; each changed CALL resolves the same symbol at its new VA.
comparisons={}
for n in ['__nx_dynamic','memset','svcSetMemoryPermission','svcSetMemoryAttribute']:
 x=code(pb,ps,py,n);z=code(b,ss,y,n);assert len(x)==len(z)>0
 changes=[]
 for i in range(0,len(x),4):
  a=struct.unpack_from('<I',x,i)[0];c=struct.unpack_from('<I',z,i)[0]
  if a==c:continue
  assert a>>26==c>>26==37,(n,i,hex(a),hex(c))
  def dest(word,pc):
   imm=word&0x3ffffff
   if imm&(1<<25):imm-=1<<26
   return pc+imm*4
  old=dest(a,py[n][3]+i);new=dest(c,y[n][3]+i)
  names=[k for k,q in py.items() if q[3]==old and k in y and y[k][3]==new];assert names,(n,i)
  changes.append(dict(offset=i,old_target=old,new_target=new,symbols=names))
 comparisons[n]=dict(parent_address=py[n][3],address=y[n][3],size=len(z),only_rebound_calls=changes)
# MOD0 final image encodes the complete initial BSS clear.
modoff=struct.unpack_from('<I',at(b,ss,0,8),4)[0];mod=at(b,ss,modoff,28);assert mod[:4]==b'MOD0';vals=struct.unpack('<4s6i',mod)
bss=(modoff+vals[2],modoff+vals[3]);p=y['recomp_indirect_packed_cache'];assert bss[0]<=p[3] and p[3]+p[4]<=bss[1]
rel=rd(O/'preconstructor-t1851/relocation-comparison.json');assert rel['all_row_pointer_slots_RELR'] and rel['all_row_pointer_values_match_certified_destinations']
# RELR must never overwrite payload after its initial clear.
slots=[]
for z in ss.values():
 if z[1]==19:
  cursor=0
  for val, in struct.iter_unpack('<Q',b[z[4]:z[4]+z[5]]):
   if val&1:slots += [cursor+8*i for i in range(63) if val&(1<<(i+1))];cursor+=63*8
   else:slots.append(val);cursor=val+8
assert not any(p[3]<=a<p[3]+p[4] for a in slots)
# Guards and TLS final symbol positions, never inherited numeric offsets.
names=['stop_pending','recomp_sample_enabled','recomp_indirect_packed_cache','recomp_indirect_cache','_start','__nx_dynamic','__libnx_init','threadStart']+[n for n in y if 'quota' in n or 'native' in n and 'recomp' in n]
positions={n:y[n] for n in names if n in y}
proof=dict(task='T1866',status='REVALIDATED_UNDER_INHERITED_NORMAL_LOADER_CONTRACT',elf_sha256=sha(R/v['artifacts']['elf_final']['path']),parent_proof=dict(path=str((P/'preconstructor-publication.json').relative_to(R)),sha256=sha(P/'preconstructor-publication.json')),loader_comparison=comparisons,MOD0_address=modoff,initial_BSS=bss,payload=p,no_RELR_payload_overlap=True,rows_RELR=rel['rows'],publication='Successful normal entry: BSS cleared and all row pointers relocated before __nx_dynamic returns to entry; unchanged loader instruction semantics, CALL destinations rebound and verified. Inherited Normal coherent mapping/thread/OS context contract remains physically unverified.',final_positions=positions,limits=['No physical startup or asynchronous test','No arbitrary early caller ABI/TLS safety claim','Independent review and ISA pending'])
(O/'preconstructor-publication.json').write_text(json.dumps(proof,indent=2))
s['task']='T1866';s['status']='READY_FOR_INDEPENDENT_REVIEW';s['providers']='554 ordered LOAD exact; 545 unchanged inputs; only bare_dispatch_guest.o replaced';s['declared_changes']=['I06 exact plus sole packed hit prologue object ON; frame16 and preserved x3/x17; no TLS/payload/reset changes'];s['publication']=proof;s['final_positions']=positions;s['pending']=['Independent review','Final ISA','Physical startup','Inherited full source-object provenance'];s['packed_final_gates']['status']='STATIC_LAYOUT_REVALIDATED_RUNTIME_CONTRACT_INHERITED';s['packed_final_gates']['blocked']=[]
v.update(task='T1866',variant_id='I07-hit-prologue',status='READY_FOR_REVIEW_AND_ISA',global_pass=False,delivery_allowed=False,ftp=False)
pg=s['packed_final_gates'];pg['gate_basis']='New dependencies published before normal consumers; no assertion resolving all inherited startup indirect sites';pg['limits']=['Inherited Normal coherent mapping contract physically unverified','Independent ISA and review pending'];(O/'packed-final-gates.json').write_text(json.dumps(pg,indent=2));v['packed_final_gates']['sha256']=sha(O/'packed-final-gates.json')
v['checks']['packed_final_gates']='STATIC_LAYOUT_REVALIDATED_RUNTIME_CONTRACT_INHERITED';v['checks']['publication']='REVALIDATED_UNDER_INHERITED_NORMAL_LOADER_CONTRACT';v['blocked']=[];v['activation']='LIFT_INDIRECT_PACKED_CACHE=1 LIFT_INDIRECT_HIT_PROLOGUE=1; STATS undefined; source option default0';v['limitations']=['PARTIAL_DIAGNOSTIC: inherited objects conserved by hash without full source-object accreditation','Independent final ISA and review pending','No physical startup, asynchronous capture/resume or FPS claim; no FTP/SD allocation'];v['banks_reused']=rd(O/'preflight.json')['reusable_evidence']
(O/'startup-dossier.json').write_text(json.dumps(s,indent=2));v['startup_dossier_sha256']=sha(O/'startup-dossier.json');(O/'verification.json').write_text(json.dumps(v,indent=2))
for a in rd(P/'verification.json')['artifacts'].values():assert sha(R/a['path'])==a['sha256']
for a in rd(O/'frozen-inputs.json')+rd(O/'crt-inputs.json'):assert sha(Path(a['path']))==a['sha256']
for a in rd(O/'preflight.json')['reusable_evidence']+[rd(O/'selected-object.json')[0]['receipt']]:assert sha(Path(a['path']))==a['sha256']
(O/'closure.json').write_text(json.dumps(dict(task='T1866',parent_intact=True,frozen_inputs_postlink=True,free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},verification_sha256=sha(O/'verification.json')),indent=2))
print('FINAL_PUBLICATION_LAYOUT_READY')
