"""Read-only incremental F4 input audit; no compiler/linker/device use."""
from pathlib import Path
import hashlib,json,subprocess,sys,concurrent.futures,datetime
from elf import inspect
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2422-f4-object-isa';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
I=R/'out/t2418-switch-prepared/identity.json';ih=sha(I);m=read(I)
B=R/'out/t2330-af/isa-t2334.json';base=read(B);assert base['status']=='PASS_ISA_ONLY_INCREMENTAL'
E=R/'out/t2330-af/isa-evidence-t2334'
for n,h in base['proof_sha256'].items():assert sha(E/n)==h
baseline=read(E/'input-delta.json')['inputs'];byhash={r['sha256']:r for r in baseline}
refs={Path(r['path']).name:r for r in baseline}
auditor=R/'out/133-savedata-names-isa/audit.py';assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
recipe=R/'out/t2416-io-counter-acquire/replacement-recipe.json';reph=sha(recipe);rep=read(recipe)['rows'][0]
assert sha(rep['object'])==rep['object_sha256'] and sha(rep['compile_receipt'])==rep['compile_receipt_sha256']
inputs=dict(m['inputs']);old=m['corpus']['code_139.o'];assert inputs.pop(old['path'])==old['sha256'];inputs[rep['object']]=rep['object_sha256']
save(O/'effective-inputs.json',dict(source_inventory_sha256=ih,replacement_recipe_sha256=reph,inputs=inputs))
preserved=[];changed=[];gaps=[]
for p,h in inputs.items():
 assert sha(p)==h,p
 row=dict(path=p,sha256=h,member=Path(p).name)
 if h in byhash:preserved.append(dict(row,reference=byhash[h],baseline_receipt_sha256=sha(B)))
 elif p.endswith('.o'):changed.append(row)
 else:gaps.append(dict(row,reason='Changed non-object/archive requires member-level final selected-input audit'))
print('inventory',len(inputs),'new objects',len(changed),'inherited',len(preserved),'gaps',len(gaps),flush=True)
def audit(row):
 h=row['sha256'];out=O/(h+'.isa.json');cov=O/(h+'.coverage.json')
 if cov.exists():
  d=read(cov);assert d['sha256']==h and d['auditor_sha256']==sha(auditor) and d['inspector_sha256']==sha(Path(__file__).with_name('elf.py')) and sha(out)==d['audit_result_sha256'];return d
 subprocess.run([sys.executable,str(auditor),row['path'],str(out)],check=True,stdout=subprocess.DEVNULL)
 a=read(out);assert a['decoded_words']>0 and not a['prohibited'] and not a['observed_sme_sve'],row
 c=inspect(row['path']);assert not c['raw_forbidden_hits']
 # AArch64 relocation vocabulary inherited from the whole audited reference.
 allowed=set()
 # Standard static AArch64 relocations emitted by this corpus/toolchain; final ranges pending.
 allowed={257,258,259,260,261,262,263,264,265,266,267,268,269,270,271,272,273,274,275,276,277,278,279,280,282,283,284,285,286,299}
 unknown=set(map(int,c['relocation_types']))-allowed
 ref=refs.get(row['member']);comparison=None
 if ref:
  r=inspect(ref['path']);comparison=dict(reference_path=ref['path'],reference_sha256=ref['sha256'],reference_relocation_count=r['relocation_count'],reference_relocation_types=r['relocation_types'],count_delta=c['relocation_count']-r['relocation_count'])
 assert sha(row['path'])==h
 d=dict(row,auditor_sha256=sha(auditor),inspector_sha256=sha(Path(__file__).with_name('elf.py')),audit_result=str(out),audit_result_sha256=sha(out),decoded_words=a['decoded_words'],reference_comparison=comparison,unclassified_relocation_types=sorted(unknown),**c)
 save(cov,d);return d
with concurrent.futures.ThreadPoolExecutor(2) as pool:rows=list(pool.map(audit,changed))
assert sha(I)==ih and sha(recipe)==reph
for p,h in inputs.items():assert sha(p)==h
save(O/'preserved.json',preserved)
for r in rows:
 if r['unclassified_relocation_types']:gaps.append(dict(path=r['path'],sha256=r['sha256'],reason='Unclassified relocation kinds',types=r['unclassified_relocation_types']))
d=dict(task='T2422',status='OBJECT_COVERAGE_FINAL_BINDING_PENDING',inventory_sha256=ih,replacement_recipe_sha256=reph,baseline_receipt_sha256=sha(B),effective_inventory_sha256=sha(O/'effective-inputs.json'),preserved_ledger_sha256=sha(O/'preserved.json'),total_inputs=len(inputs),audited_objects=rows,preserved_inputs=len(preserved),gaps=gaps,decoded_words=sum(r['decoded_words'] for r in rows),relocations=sum(r['relocation_count'] for r in rows),pending=['Final selected ELF/archive-member inventory, executable LOAD/map binding and resolved relocation ranges/veneers','ELF/NRO check_nro identity and libgcc guard validation','Source-to-object provenance is separate; inherited gaps remain'],limits=['Existing policy decoder and raw-word sweep, not exhaustive architectural/semantic proof','No final ELF/NRO approval, weak-memory proof or performance claim'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
save(O/'verification.json',d);print('DONE',len(rows),d['decoded_words'],d['relocations'],'gaps',len(gaps),flush=True)
