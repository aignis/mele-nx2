"""Incremental object-only ISA preparation; final ELF/NRO binding mandatory later."""
from pathlib import Path
import hashlib,json,subprocess,concurrent.futures,struct,collections,sys,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2399-fp-isa';C=R/'out/t2382-t2388-fp-candidate';A=R/'out/t2330-af';E=A/'isa-evidence-t2334'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
O.mkdir(exist_ok=False)
auditor=R/'out/133-savedata-names-isa/audit.py'
subprocess.run([sys.executable,str(W/'scripts/t2176/materialize_auditor.py'),str(R)],check=True)
assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
base=json.loads((A/'isa-t2334.json').read_text());assert base['status']=='PASS_ISA_ONLY_INCREMENTAL'
for name,h in base['proof_sha256'].items():assert sha(E/name)==h
baseline=json.loads((E/'input-delta.json').read_text());baseline_by={x['path']:x['sha256'] for x in baseline['inputs']}
m=json.loads((C/'delivery.json').read_text());assert len(m['objects'])==466
ref=json.loads((R/'out/t2382-fp-corpus-plan/application-plan.json').read_text());ref_by={x['member']:x for x in ref['objects']}
# Relocation parser validates section/symbol indices, offsets and allowed kinds vs exact reference.
def inspect(path):
 b=Path(path).read_bytes();assert b[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH',b,16)==(1,183)
 off=struct.unpack_from('<Q',b,40)[0];size,n,ni=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*size) for i in range(n)];st=ss[ni];names=b[st[4]:st[4]+st[5]]
 def name(s):return names[s[0]:names.index(0,s[0])].decode()
 executable=[];hits=[];types=collections.Counter();relocations=0
 for s in ss:
  if s[2]&4:
   assert s[5]%4==0;executable.append(dict(section=name(s),bytes=s[5],words=s[5]//4))
   for i,(word,) in enumerate(struct.iter_unpack('<I',b[s[4]:s[4]+s[5]])):
    if (word&0xffffffe0)==0x04e0e3e0 or word in (0xd503447f,0xd503467f,0x04305a10,0xd500401f) or (word&0xfffffff0)==0xe1206200 or (word&0xffffffe0) in (0xd53bd040,0xd53be040,0xd53b4240,0xd53bd0a0):hits.append(dict(section=name(s),offset=i*4,word=hex(word)))
  if s[1] in (4,9):
   assert s[1]==4 and s[9]==24 and s[5]%24==0 and s[6]<n and s[7]<n
   sym=ss[s[6]];target=ss[s[7]];assert sym[1]==2 and sym[9]==24
   for pos in range(s[4],s[4]+s[5],24):
    addr,info,addend=struct.unpack_from('<QQq',b,pos);typ=info&0xffffffff;index=info>>32
    assert addr<target[5] and index<sym[5]//24
    types[str(typ)]+=1;relocations+=1
 return dict(executable=executable,raw_executable_words=sum(x['words'] for x in executable),raw_forbidden_hits=hits,relocation_count=relocations,relocation_types=dict(types))
changed=[];preserved=[]
for row in m['objects']:
 name=row['member'];p=Path(row['path']);old=Path(ref_by[name]['reference_object'].replace('V:\\','/mnt/v/').replace('\\','/'));assert sha(p)==row['sha256'];assert sha(old)==ref_by[name]['object_sha256']
 assert baseline_by[str(old)]==sha(old),'Reference not accredited by T2334'
 if row.get('changed',False):changed.append(dict(row,reference_object=str(old),reference_sha256=sha(old)))
 else:assert sha(p)==sha(old);preserved.append(dict(member=name,path=str(p),sha256=sha(p),inherited_from=str(old),baseline_ISA_sha256=sha(A/'isa-t2334.json')))
assert len(changed)==93 and len(preserved)==373
save(O/'preserved.json',preserved)
def audit(row):
 p=Path(row['path']);out=O/(row['member']+'.isa.json');subprocess.run([sys.executable,str(auditor),str(p),str(out)],check=True,stdout=subprocess.DEVNULL)
 scan=json.loads(out.read_text());assert not scan['prohibited'] and not scan['observed_sme_sve'] and scan['decoded_words']>0
 cur=inspect(p);old=inspect(row['reference_object']);assert not cur['raw_forbidden_hits']
 assert set(cur['relocation_types'])<=set(old['relocation_types'])
 assert cur['relocation_count']==old['relocation_count'],'Unexpected relocation count delta'
 assert sha(p)==row['sha256']
 result=dict(member=row['member'],path=str(p),sha256=sha(p),reference_sha256=row['reference_sha256'],decoded_words=scan['decoded_words'],audit_result=str(out),audit_result_sha256=sha(out),relocation_reference_types=old['relocation_types'],**cur)
 save(O/(row['member']+'.coverage.json'),result);return result
with concurrent.futures.ThreadPoolExecutor(2) as pool:rows=list(pool.map(audit,changed))
result=dict(task='T2399',status='PASS_INCREMENTAL_OBJECTS_ONLY_FINAL_BINDING_PENDING',candidate_manifest_sha256=sha(C/'delivery.json'),baseline_ISA_sha256=sha(A/'isa-t2334.json'),baseline_input_inventory_sha256=sha(E/'input-delta.json'),auditor_sha256=sha(auditor),changed_objects=rows,preserved_objects=373,preserved_ledger_sha256=sha(O/'preserved.json'),decoded_words=sum(x['decoded_words'] for x in rows),raw_executable_words=sum(x['raw_executable_words'] for x in rows),relocations=sum(x['relocation_count'] for x in rows),pending=['E2 link/check_nro with selected input identity: no ELF/NRO exists for this receipt','Compare all final direct inputs/archives to T2334; audit any extra changed input','Bind executable input sections and resolved relocations through map to executable LOADs; account linker stubs/discarded sections','Bind ELF to NRO and revalidate final libgcc guards/read-only zero target addresses'],limits=['Existing ISA policy auditor and raw forbidden-word sweep; not exhaustive architectural extension/control-flow or semantic proof','Object relocations have valid symbol/section indices and offsets and unchanged count/kinds; final symbol resolution/ranges pending','373 corpus inputs inherited only by exact hash; no runtime/renderer inheritance claimed before final composition','Not an NRO approval; no Thor, compiler, runtime code change or performance claim'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
save(O/'verification.json',result);print('PASS object-only',len(rows),'objects',result['decoded_words'],'decoded words',result['relocations'],'relocations; final binding pending')
