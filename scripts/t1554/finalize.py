"""T1554 (candidata PARTIAL): bind final controls and artifacts, no approval/upload."""
from pathlib import Path
import hashlib,json,subprocess,shutil
R=Path('/home/icasula/e2-t1554-compose130'); O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-dispatch-prepared'); P=O.parent/'130-partial-stop'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
i=read(O/'identity-effective.json'); i['build_id']=(O/'130-bounded-dispatch-ME1.nro').read_bytes()[0x40:0x50].hex(); controls=read(O/'effective-controls.json'); assert controls['status']=='PASS'
# Do not inherit superseded 127 coverage/review/physical claims.
for key in ['savedata_binding_sha256','savedata_commit','new_targets','qemu_cases','replaced_cpu','checks','immutable_packages_verified','unchanged_runtime_objects','unchanged_corpus_objects','audit_scope','physical_validation']:
 i.pop(key,None)
i['linker_layout']=dict(base_path='/opt/devkitpro/libnx/switch.ld',base_sha256=sha('/opt/devkitpro/libnx/switch.ld'),original_specs_sha256=sha('/opt/devkitpro/libnx/switch.specs'),effective_specs_sha256=sha(O/'switch-metadata.specs'),order='runtime INSERT, CPU INSERT, unchanged SDK switch.ld',fixture='minimal SDK ld: base-first rejected, INSERT-first passed')
i.update(composition_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),status='LINK CHECK_NRO CONTROLS PASS; REVIEW ISA PENDING',controls=controls,candidate_ready=True,upload_approved=False,physical_validation=False,review='PENDING',ISA='PENDING',FTP=False,audit_scope='full candidate; corpus and runtime changed',function_proof='validate_link.json')
dump('identity-effective.json',i)
for name,h in read(P/'receipt.json')['prior_manifests'].items():assert sha(O.parent/name/'SHA256SUMS')==h,name
receipt=dict(i);receipt.update(shim_repair=read(O/'repaired-runtime/receipt.json'),shim_repair_receipt_sha256=sha(O/'repaired-runtime/receipt.json'),selected_inputs_sha256=sha(O/'selected-inputs.json'),identity_sha256=sha(O/'identity-effective.json'),link_command_sha256=sha(O/'link-command.json'),validate_link_sha256=sha(O/'validate_link.json'),controls_sha256=sha(O/'effective-controls.json'),prior_deliveries_unchanged=True)
dump('receipt.json',receipt)
dump('function-code-proof.json',dict(status='PASS',scope='immutable metadata and private executable targets in unstripped final ELF; no whole-game execution',validation=read(O/'validate_link.json'),producer_proofs=str(O.parent/'130-bounded-cpu/proof'),full_coverage=False))
prep=read(O/'preparation.json');prep.update(candidate_ready=True,link_permitted=True,state='CANDIDATE_COMPOSED_REVIEW_ISA_PENDING',cpu_ready=True,cpu_recipe=dict(path=str(O.parent/'130-bounded-cpu-pie/RECIPE.txt'),exists=True,sha256=sha(O.parent/'130-bounded-cpu-pie/RECIPE.txt')),final_identity_sha256=sha(O/'identity-effective.json'),superseded_runtime_selection='selected-inputs.json');dump('preparation.json',prep)
for n in ['compose.py','controls.py','elfutil.py','validate_link.py','repair_shim.py','finalize.py','RECIPE.txt']:shutil.copy2(R/'scripts/t1554'/n,O/n)
shutil.copy2(O.parent/'127-jumptable-corpus-prepared/test-preset.json',O/'test-preset.json')
(O/'partial-mode-preset.json').write_text(json.dumps(dict(mode='PARTIAL',soft_flags=False,clean=False,teardown='FORBIDDEN',quiescence='UNKNOWN',CPU='e1cf9df1',runtime='e1cf9df1',runtime_base='7c9b52fe2',certified_local_rows=208110,full_coverage=False),indent=2)+'\n')
files=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
(O/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.relative_to(O)}\n' for p in files))
print('FINAL PASS',json.dumps(i['NRO']), 'manifest files',len(files))
