"""Prepare N03 incremental ISA evidence; never compile, link, FTP or run banks.
Run with WSL Python. Final candidate verdict deliberately requires a separate final gate.
"""
import datetime, hashlib, json
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2')
O=R/'out/night-20261201/N03-indirect-hash'
P=R/'out/night-20261201/N02-indirect-counter'
E=O/'isa-evidence-t1787'
E.mkdir(exist_ok=True)
def read(p): return json.loads(Path(p).read_text('utf-8-sig'))
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''): h.update(b)
 return h.hexdigest()
def resolve(p): return Path(p) if p.startswith('/') else R/p
def dump(p,x): Path(p).write_text(json.dumps(x,indent=2)+'\n')
def check(x):
 p=resolve(x['path']); assert sha(p)==x['sha256'],str(p)
 if 'bytes' in x: assert p.stat().st_size==x['bytes'],str(p)
pf=read(O/'preflight.json')
for key in ('recipe','frozen_inputs','link_command','corpus_response','expected_ordered_LOAD'):
 check(pf[key])
for key in ('parent_evidence','reusable_producer_evidence','tool_identities'):
 for x in pf[key]: check(x)
parent=read(P/'isa.json')
assert parent['status']=='PASS_ISA_ONLY'
assert sha(P/'isa.json')==sha(O/'parent/isa.json')
for k,x in pf['parent_artifacts'].items():
 assert parent['hashes']['artifacts'][k]==x['sha256']; check(x)
for p,h in parent['evidence'].items(): assert sha(R/p)==h,p
rec=read(resolve(pf['recipe']['path']))
receipt=read(O/'producer-compile-receipt.json')
obj=resolve(rec['object'])
assert sha(obj)==rec['object_sha256']==receipt['object']['sha256']
assert sha(resolve(rec['receipt']))==rec['receipt_sha256']
frozen=read(O/'frozen-inputs.json'); old=read(P/'frozen-inputs.json')
assert len(frozen)==len(old)==546
rows=[]
for i,(a,b) in enumerate(zip(frozen,old)):
 check(a)
 assert Path(a['path']).name==Path(b['path']).name
 name=Path(a['path']).name
 if name=='dispatch_gen.o':
  assert a['sha256']==rec['before_sha256']
  selected=dict(a,path=str(obj),sha256=rec['object_sha256'],bytes=obj.stat().st_size)
 else:
  assert a['sha256']==b['sha256']; selected=a
 rows.append(dict(group='corpus' if i<466 else 'runtime' if i<532 else 'archive',parent=a,selected=selected,changed=selected['sha256']!=a['sha256']))
assert sum(x['changed'] for x in rows)==1
assert [x['selected']['path'] for x in rows if x['changed']]==[str(obj)]
normalize=lambda a:['MAP' if x.startswith('-Wl,-Map,') else 'OUTPUT' if i and a[i-1]=='-o' else x for i,x in enumerate(a)]
assert normalize(read(O/'link-command.json')['command'])==normalize(read(O/'parent/link-command.json')['command'])
assert len(read(O/'expected-loads.json'))==554
scan=read(O/'producer-isa-object.json')
assert scan['decoded_words']==77 and not scan['prohibited'] and not scan['observed_sme_sve']
# Producer receipt/results bind this reused object audit to the accredited object.
assert sha(O/'producer-results.json')==rec['results_sha256']
dump(E/'input-comparison.json',dict(status='PASS_PREPARATION',total=546,unchanged=545,rows=rows))
plan=dict(status='PREPARED_NOT_EXECUTED',inherited_parent_isa_sha256=sha(P/'isa.json'),object_sha256=sha(obj),object_decoded_words=77,object_text_bytes=308,checks_required=[
 'verification.json clean_link and check_nro PASS; hash every definitive artifact before and after audit',
 'Exact 554 ordered map LOAD records and 546 selected-input hashes; only dispatch_gen.o differs',
 'Final map attributes lookup, table and index to selected object; check lookup relocations, 75320 row target identities and exact index payload',
 'Final ELF executable-section and PT_LOAD coverage, raw ISA sweep and inherited libgcc guard proof; layout moves forbid inheriting final-address scans',
 'NRO executable/RO/data segments match definitive ELF excluding NRO header; zero padding verified',
 'Retain PARTIAL_DIAGNOSTIC provenance and ISA-only limit; independent startup/functional review separate'])
dump(E/'coverage-and-binding-plan.json',plan)
vp=O/'verification.json'
result=dict(task='T1787',status='WAITING_FINAL_LINK_VERIFICATION' if not vp.exists() else 'READY_FOR_FINAL_AUDIT',verdict='PENDING',global_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),preflight_sha256=sha(O/'preflight.json'),parent_isa_sha256=sha(P/'isa.json'),object_sha256=sha(obj),receipt_sha256=sha(O/'producer-compile-receipt.json'),comparison=dict(total=546,unchanged=545,changed=['dispatch_gen.o'],ordered_LOAD_expected=554),reused_object_audit=scan,coverage_and_binding=plan,blocking_input=str(vp),evidence={str(p.relative_to(R)):sha(p) for p in E.iterdir() if p.is_file()},producer_handoff=dict(T1781='dbbdd910074f573e88e5b161aae05c7cf7ab12cc',T1785='4e4291a230a49a3c8aa34c25bc4e53028e5fea38'),limits=['Preparation only; no final ELF/NRO ISA approval','No compilation, link, FTP or repeated functional banks','Inherited source-object provenance remains PARTIAL_DIAGNOSTIC'])
dump(O/'isa.json',result)
print(result['status'], '546 verified; 545 unchanged; 77 object instructions reused')
