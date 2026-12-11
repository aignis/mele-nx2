"""Pin exact composition and bank provenance without promoting physical coverage."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3457';W=Path(__file__).resolve().parents[2]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=load(O/'delivery.json');s=load(O/'link-selection.json');base=load(R/'out/t3350/link-selection.json');rows=load(R/'out/t3453/objects.json')['objects'];ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
changed=[];reused=[]
for p,h in s['selected']['switch'].items():
 assert sha(p)==h
 if p in base['selected']['switch']:assert base['selected']['switch'][p]==h;reused.append(dict(path=p,sha256=h,attribution='conserved by hash; not full source-to-object accreditation'))
 else:changed.append(dict(path=p,sha256=h))
a=base['archive']['archive'];b=s['archive']['archive'];members=subprocess.check_output([ar,'t',a],text=True).splitlines();assert members==subprocess.check_output([ar,'t',b],text=True).splitlines()
archive=[]
for name in members:
 old=hashlib.sha256(subprocess.check_output([ar,'p',a,name])).hexdigest();new=hashlib.sha256(subprocess.check_output([ar,'p',b,name])).hexdigest()
 assert old==new or name=='backend.cpp.o',name
 archive.append(dict(member=name,old=old,selected=new,changed=old!=new))
deltas=[]
for row in rows:
 old=next(x for x in base['objects']if x['member']==row['member']);deltas.append(dict(member=row['member'],reference_sha256=old['sha256'],selected_sha256=row['sha256'],bytes_changed=old['sha256']!=row['sha256']))
selection=dict(object_deltas=deltas,task='T3457',nro=next(x for x in d['files']if x['path'].endswith('.nro')),elf=next(x for x in d['files']if x['path'].endswith('switch-nx2.elf')),selection_sha256=sha(O/'link-selection.json'),required_objects=rows,changed_inputs=changed,reused_inputs=reused,archive_members=archive,optional_Blackbox_added=False,reference='T3350',provenance='PARTIAL_DIAGNOSTIC',limits=['Unchanged inputs conserved by hash only; prior attribution limitations retained.'])
(O/'review-isa-inputs.json').write_text(json.dumps(selection,indent=2))
print(json.dumps(dict(nro=selection['nro'],elf=selection['elf'],selection_sha256=selection['selection_sha256'],changed_inputs=len(changed),archive_changed=[x['member']for x in archive if x['changed']]),indent=2),flush=True)
if not (O/'reader-tests.json').exists():raise SystemExit(0)
bank=load(O/'reader-tests.json');binary=load(O/'producer/binary.json');identity=load(O/'bank-identity.json');assert sha(identity['nro'])==identity['nro_sha256'];assert sha(binary['path'])==binary['sha256']
for case in bank['cases']:
 for p,h in case['originals'].items():assert sha(p)==h
for gp,row in load(O/'producer/sources.json').items():
 data=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',row['commit']+':'+gp]);assert hashlib.sha256(data).hexdigest()==row['sha256']
positive=[]
for case in bank['cases']:
 r=load(case['full_reader'])
 if case['control']['eligible']:
  assert all(r[k]for k in ['core_complete','clock_coverage','presentation_cut_coverage','image_interval_complete']);assert r['acquisition_control']['eligible'];assert not r['scene_coverage'] and not r['complete']
  positive.append(dict(case=case['case'],core_complete=r['core_complete'],clock_coverage=r['clock_coverage'],acquisition_control=r['acquisition_control']['eligible'],frames=r['frames']))
d.update(task='T3457',selection=str(O/'link-selection.json'),selection_sha256=sha(O/'link-selection.json'),review_ISA_inputs=str(O/'review-isa-inputs.json'),bank_identity=identity,bank_binary=binary,bank_result=str(O/'reader-tests.json'),bank_result_sha256=sha(O/'reader-tests.json'),positive_results=positive,bank_cases=len(bank['cases']),complete=False,global_pass=False,physical_context_complete=False,scene_ready=None,bank_executes_final_NRO=False,limits=['ARM64 QEMU executes a separate controlled producer ELF, never the final NRO.','Exact final NRO build/session/mark configured before original writer publication; originals not rewritten.','CPU/OS/GPU/presentation and 1x1 pixels are controlled; Horizon and physical HUD/scene/scanout remain unobserved.','Inherited attribution partial; no global PASS.','Auto-exit/finalization/result presentation exercised by real lifecycle in producer bank; physical exit unobserved.'],pending=['Exact NRO review and incremental ISA','E3/T3456 physical HUD visibility evidence','Real console acquisition and unknown physical scene context'])
(O/'delivery.json').write_text(json.dumps(d,indent=2));print('PASS final identity producer -> immutable originals -> strict reader; physical context unknown')
