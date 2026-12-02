"""Independent I04 incremental ISA preparation; no build/link/banks/FTP."""
from pathlib import Path
import hashlib,json,struct,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I04-memcmp';I=O.parent/'I02-quota-native';Q=O.parent/'fast-memcmp-active';E=O/'isa-evidence-t1831';E.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def put(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def resolve(p):return Path(p) if p.startswith('/') else R/p
def check(x):
 p=resolve(x['path']);assert sha(p)==x['sha256'],str(p)
 if 'bytes' in x:assert p.stat().st_size==x['bytes']
q=read(Q/'compose-recipe.json');parent=read(I/'isa.json');assert parent['status']=='PASS_ISA_ONLY'
assert parent['hashes']['verification']==sha(I/'verification.json')==q['parent']['sha256']
for n,h in parent['evidence'].items():assert sha(resolve(n))==h,n
for n,h in q['evidence'].items():assert sha(Q/n)==h,n
for n,h in q['reused_evidence']['sha256'].items():assert sha(R/q['reused_evidence']['base_path']/n)==h,n
sub=q['substitution'][0]
for x in [sub['before'],sub['after'],sub['receipt'],q['quota_preserved']]:check(x)
receipt=read(resolve(sub['receipt']['path']));assert receipt['object']['sha256']==sub['after']['sha256']
assert '-DME1_FAST_MEMCMP_DEFAULT=1' in receipt['command']
for x in receipt['sources']+receipt['headers']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
base=read(I/'frozen-inputs.json');after=[dict(x) for x in base];rows=[]
for a,b in zip(base,after):
 check(a)
 if Path(a['path']).name=='lift_dispatch.o':
  assert a['sha256']==sub['before']['sha256'];b.update(sub['after'])
 check(b);rows.append(dict(parent=a,selected=b,changed=a['sha256']!=b['sha256']))
assert len(rows)==546 and sum(x['changed'] for x in rows)==1
if (O/'frozen-inputs.json').exists():
 actual=read(O/'frozen-inputs.json');assert len(actual)==546
 for a,b in zip(after,actual):assert a['sha256']==b['sha256'] and Path(a['path']).name==Path(b['path']).name
put(E/'input-comparison.json',dict(total=546,unchanged=545,rows=rows,final_selection_pending=True))
obj=resolve(sub['after']['path']);b=obj.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);assert h[2]==183
ss=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])];z=ss[h[13]];names=b[z[4]:z[4]+z[5]]
name=lambda s:names[s[0]:names.index(0,s[0])].decode()
relocs=[];execsecs=[]
for s in ss:
 if s[2]&4:execsecs.append(dict(name=name(s),bytes=s[5],sha256=hashlib.sha256(b[s[4]:s[4]+s[5]]).hexdigest()))
 if s[1]!=4 or name(s).startswith('.rela.debug'):continue
 sy=ss[s[6]];st=ss[sy[6]];strings=b[st[4]:st[4]+st[5]]
 for off,info,addend in struct.iter_unpack('<QQq',b[s[4]:s[4]+s[5]]):
  no,kind,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,sy[4]+(info>>32)*sy[9]);sn=strings[no:strings.index(0,no)].decode()
  relocs.append(dict(section=name(ss[s[7]]),offset=off,type=info&0xffffffff,symbol=sn,symbol_section=idx,symbol_value=val,addend=addend))
scan=read(Q/'ON/lift_dispatch.o.isa.json');assert not scan['prohibited'] and not scan['observed_sme_sve'] and scan['decoded_words']==1290
put(E/'object-binding.json',dict(status='PASS_OBJECT_ONLY',object_sha256=sha(obj),receipt_sha256=sha(resolve(sub['receipt']['path'])),reused_isa_sha256=sha(Q/'ON/lift_dispatch.o.isa.json'),decoded_words=1290,executable_sections=execsecs,relocations=relocs,relocations_link_binding_pending=True))
plan=['Verify definitive verification.json clean_link/check_nro and every artifact hash before/after audit','Verify final 546 selected inputs and 554 LOAD providers; only ON lift_dispatch.o changed; OFF excluded','Bind every allocated selected object section and supported relocation to actual linked providers; account for discarded sections and veneers explicitly','Final executable-section/segment decoder and raw-word coverage; no address-only inheritance','Revalidate readonly-zero libgcc guards, unwind instructions and wrappers on final ELF','Compare all mapped NRO bytes against ELF excluding generated 128-byte header; verify zero alignment padding','Retain partial inherited source-object provenance, no global PASS or physical claim']
put(E/'final-plan.json',dict(status='PENDING_FINAL_ARTIFACTS',checks=plan))
result=dict(task='T1831',status='WAITING_FINAL_LINK_VERIFICATION',verdict='PENDING',global_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),recipe_sha256=sha(Q/'compose-recipe.json'),parent_isa_sha256=sha(I/'isa.json'),parent_verification_sha256=sha(I/'verification.json'),object_sha256=sha(obj),checks=dict(total_inputs=546,unchanged=545,changed=['lift_dispatch.o'],object_decoded_words=1290,object_ISA_reused=True,receipt_headers=len(receipt['headers']),quota_preserved=True),blocking_input='out/night-20261201/I04-memcmp/verification.json',final_required=plan,evidence={str(p.relative_to(R)):sha(p) for p in E.iterdir() if p.is_file()},limits=['Preparation only; no final ELF/NRO ISA approval','PARTIAL_DIAGNOSTIC inherited source-object provenance; no global PASS','No compilation, link, repeated functional banks, FTP or physical validation'])
put(O/'isa.json',result);print(result['status'],'546 selected inputs; 545 inherited; object ISA1290; relocations',len(relocs))
