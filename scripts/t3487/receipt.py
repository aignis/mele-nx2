"""Assemble existing Blackbox evidence only; never execute or approve a candidate."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3487';O.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def ref(relative):
 p=R/relative
 return dict(path=relative,sha256=sha(p),bytes=p.stat().st_size)
def save(name,x):(O/name).write_text(json.dumps(x,indent=2,ensure_ascii=True))
N='8f68c2ed136abfc12a1d8c141966278418688b93d48794348d3caf6e1768e712'
nro=ref('out/t3439/T3439-N3.3-BLACKBOX-ME1.nro');assert nro['sha256']==N
native=load(R/'out/t3444/native-receipt.json');direct=load(R/'out/t3444/receipt.json');isa=load(R/'out/t3443/receipt.json')
for x in [native,direct,isa]:assert x['nro_sha256']==N
for p,h in native['prior_evidence'].items():assert sha(R/p)==h,p
selection=ref('out/t3439/link-selection.json');assert selection['sha256']==isa['selection_sha256']
for p,key in [('out/t3439/switch-nx2.elf','elf_sha256'),('out/t3439/switch.map','map_sha256')]:assert sha(R/p)==isa[key]
# Preserve the existing review verbatim, separate from later orchestration approval.
trace=R/'.relevo/trazas/617005c5-2026-12-05T07-38-36.md';lines=trace.read_text(encoding='utf-8').splitlines()
i=next(i for i,l in enumerate(lines)if l.startswith('ESTADO: hecho (T3442)'))
review=dict(task='T3442',source=dict(path=str(trace),sha256=sha(trace),first_line=i+1,last_line=i+5),text='\n'.join(lines[i:i+5]),scope='Existing review for exact NRO only; not final approval')
assert '8f68c2ed' in review['text'];save('review-t3442.json',review)
observed=[]
for task in ['t3475','t3484']:
 a=load(R/'out'/task/'analysis.json');black=next(x for x in a['runs']if x['label']=='blackbox');assert black['nro_sha256']==N
 result=load(R/'out'/task/'results.json')
 for row in result['runs']:
  assert sha(R/'out'/task/row['label']/'qemu.log')==row['log_sha256']
 observed.append(dict(task=task.upper(),analysis=ref('out/'+task+'/analysis.json'),results=ref('out/'+task+'/results.json'),invocations=ref('out/'+task+'/invocations.json'),start=ref('out/'+task+'/execution-started.json'),restoration=ref('out/'+task+'/restoration.json'),runs=[dict(label=x['label'],nro_sha256=x['nro_sha256'],rc=x['rc'],external_timeout=x['external_timeout'],last_boot=x['last_boot'],errors=x['exact_diagnostics'],marker_observed=x['marker_observed'],closure=x['closure'],phase_gates=x.get('phase_gates'),global_pass=False)for x in a['runs']]))
assert [x['rc']for x in observed[0]['runs']]==[124,124,124]
assert [x['rc']for x in observed[1]['runs']]==[124,0,0]
receipt=dict(task='T3487',status='INDEPENDENT_EVIDENCE_ASSEMBLED_FINAL_APPROVAL_NOT_DECLARED',nro=nro,selection=selection,reused_receipt=ref('out/t3444/native-receipt.json'),review=ref('out/t3487/review-t3442.json'),isa=dict(receipt=ref('out/t3443/receipt.json'),status=isa['status'],changed_objects=len(isa['changed']),coverage=isa['coverage'],full_final_counts=isa['full_final_counts']),directed=dict(receipt=ref('out/t3444/receipt.json'),status=direct['status'],cases=direct['results'],limits=direct['limits']),native_vulkan=dict(receipt=ref('out/t3444/native-receipt.json'),status=native['status'],rgba_equal=native['rgba_equal'],limits=native['limits']),composition=ref('out/t3439/delivery.json'),diagnostic_off=ref('out/t3439/diagnostic-off.json'),isolation=ref('out/t3439/isolation.json'),qemu=observed,t3484_verification=ref('out/t3484/verification.json'),divergence=dict(status='PENDING_INVESTIGATOR',t3475='All three external timeout rc=124',t3484='Control external timeout rc=124; Blackbox and diagnostic record vk_instance result=-3, assertion and abort then host rc=0',causal_attribution='Not established; do not infer a unique cause or assign divergence to Blackbox'),decisions=['872: limited Blackbox exception does not equate to graphical QEMU PASS','Orchestrator T3487: deliver independent evidence now; final approval not declared'],limits=['Evidence aggregation only: no tests, NRO executions, compilation or FTP.','T3444 historical pending-QEMU wording is retained verbatim; newer T3475/T3484 observations are linked separately.','Native x86-64 Vulkan pair is not execution of the Switch NRO or Horizon driver.','No guest arena/load accreditation in T3484; no graphics, capture, automatic closure or performance acceptance.','No claim that 100-second autonomous performance/progress/exit requirements were verified by this receipt.'],delivery=dict(branch='e2/t3487-alternative-receipt',source_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),generator_sha256=sha(Path(__file__))))
save('receipt.json',receipt);print('T3487 existing evidence linked; exact NRO/selection/ISA/receipts/log hashes verified; approval NOT declared')
