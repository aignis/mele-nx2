"""Independent I02 ISA preparation. Never build, link, FTP or rerun banks."""
from pathlib import Path
import hashlib,json,datetime,struct,collections
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I02-quota-native';I=R/'out/night-20261201/I01-dispatch-control';Q=R/'out/night-20261201/quota-native';E=O/'isa-evidence-t1807';E.mkdir(exist_ok=True)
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
pf=read(O/'preflight.json');parent=read(I/'isa.json');assert parent['status']=='PASS_ISA_ONLY'
assert parent['hashes']['verification']==sha(I/'verification.json')==pf['parent_verification']['sha256']
for k in ['recipe','frozen_inputs','parent_effective_inputs','link_command','corpus_response','expected_ordered_LOAD','crt_inputs','parent_nacp','incremental_expectations']:check(pf[k])
for x in pf['reusable_evidence']+pf['tool_identities']:check(x)
for x in read(O/'crt-inputs.json'):check(x)
for p,h in parent.get('evidence',{}).items():assert sha(resolve(p))==h,p
rows=[];before=read(O/'parent-effective-inputs.json');after=read(O/'frozen-inputs.json');assert len(before)==len(after)==546
for a,b in zip(before,after):
 check(a);check(b);assert Path(a['path']).name==Path(b['path']).name
 rows.append(dict(name=Path(b['path']).name,parent=a,selected=b,changed=a['sha256']!=b['sha256']))
assert [x['name'] for x in rows if x['changed']]==['bare_dispatch_guest.o']
sub=pf['substitution'][0];obj=resolve(sub['after']['path']);receipt=read(resolve(sub['receipt']['path']));assert receipt['object']['sha256']==sha(obj)
scan=read(Q/'bare_dispatch_guest.o.isa.json');assert not scan['prohibited'] and not scan['observed_sme_sve']
# Parse both ELF objects directly, verifying actual TLS relocation entries and barriers.
def elf(p):
 b=Path(p).read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);ss=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])];st=ss[h[13]];names=b[st[4]:st[4]+st[5]];named={names[s[0]:names.index(0,s[0])].decode():s for s in ss};return b,ss,named
b,ss,ns=elf(obj);old,_,ons=elf(resolve(sub['before']['path']));t=ns['.text'];ot=ons['.text'];assert t[5]-ot[5]==40
code=b[t[4]:t[4]+t[5]];oc=old[ot[4]:ot[4]+ot[5]]
barriers=lambda x:[hex(w) for (w,) in struct.iter_unpack('<I',x) if (w&0xfffff09f)==0xd503309f]
assert barriers(code)==barriers(oc) and len(barriers(code))==4
rel=ns['.rela.text'];sym=ss[rel[6]];st=ss[sym[6]];strings=b[st[4]:st[4]+st[5]];tls=[]
for p in range(rel[4],rel[4]+rel[5],rel[9]):
 off,info,addend=struct.unpack_from('<QQq',b,p);typ=info&0xffffffff
 no,kind,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,sym[4]+(info>>32)*sym[9]);name=strings[no:strings.index(0,no)].decode()
 if name in ['lift_quota_left','lift_preemptive_mode']:
  assert typ in [549,551];tls.append(dict(offset=hex(off),type=typ,symbol=name,addend=addend))
assert len(tls)==8 and collections.Counter(x['symbol'] for x in tls)==dict(lift_quota_left=4,lift_preemptive_mode=4)
assert collections.Counter(x['type'] for x in tls)=={549:4,551:4}
put(E/'input-comparison.json',dict(total=546,unchanged=545,rows=rows))
put(E/'object-binding.json',dict(status='PASS_OBJECT_ONLY',object_sha256=sha(obj),receipt_sha256=sha(resolve(sub['receipt']['path'])),reused_ISA_sha256=sha(Q/'bare_dispatch_guest.o.isa.json'),object_decoded_words=scan['decoded_words'],text_bytes=t[5],parent_text_bytes=ot[5],text_delta=40,TLS_relocations=tls,barrier_words=barriers(code),barriers_identical=True))
normalize=lambda a:['MAP' if x.startswith('-Wl,-Map,') else 'OUTPUT' if i and a[i-1]=='-o' else x for i,x in enumerate(a)]
assert normalize(read(O/'link-command.json')['command'])==normalize(read(I/'link-command.json')['command'])
assert read(O/'expected-loads.json')==read(I/'expected-loads.json') and len(read(O/'expected-loads.json'))==554
plan=dict(status='FINAL_NOT_EXECUTED',checks_required=['Final verification clean_link/check_nro PASS and definitive artifact hashes before/after','Map 554 LOAD and 546 effective selected inputs incl staged object hashes; wrappers/providers unchanged','Apply every .rela.text relocation including eight TLSLE entries to selected object and compare every linked instruction; TLS value includes ABI TP offset16','Verify effective providers and unchanged dispatch index/table/75320 destinations','Final ELF executable-section and segment coverage; full decoder/raw scan or proven relocation-aware inheritance; no address-only inheritance','Revalidate libgcc readonly-zero guards and patched unwind cntd absence','Match NRO segments to final ELF and zero padding, RELR and wrappers','Preserve PARTIAL_DIAGNOSTIC; ISA-only PASS, independent startup/functional review required'])
put(E/'final-plan.json',plan)
vp=O/'verification.json';result=dict(task='T1807',status='READY_FOR_FINAL_AUDIT' if vp.exists() else 'WAITING_FINAL_LINK_VERIFICATION',verdict='PENDING',global_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),preflight_sha256=sha(O/'preflight.json'),parent_isa_sha256=sha(I/'isa.json'),parent_verification_sha256=sha(I/'verification.json'),object_sha256=sha(obj),checks=dict(total_inputs=546,unchanged=545,changed=['bare_dispatch_guest.o'],text_delta_bytes=40,TLS_relocations=8,mode_TLS_relocations=4,barriers_preserved=4,expected_LOAD=554,object_ISA_reused=True),coverage_and_binding=plan,blocking_input=str(vp),evidence={str(p.relative_to(R)):sha(p) for p in E.iterdir() if p.is_file()},limits=['Preparation only; no final ELF/NRO ISA approval','No compilation, link, FTP or repeated functional banks','Source-object provenance inherited PARTIAL_DIAGNOSTIC; no global PASS'])
put(O/'isa.json',result);print(result['status'],'545 inherited; eight TLS relocations; +40 bytes; four barriers unchanged')
