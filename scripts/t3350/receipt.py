"""Pin final delivery, selected symbols and separate bank/visual/physical coverage."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3350';G=['git','--git-dir='+str(R/'.git')]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=load(O/'delivery.json');s=load(O/'link-selection.json');gate=load(O/'dependency-gate.json');bank=load(O/'bank-result.json');assert not gate['rebuild']and bank['acquisition_closed']
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm';ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
backend=next(r for r in s['objects']if r['member']=='backend.cpp.o');member=subprocess.check_output([ar,'p',s['archive']['archive'],'backend.cpp.o']);assert hashlib.sha256(member).hexdigest()==backend['sha256']
for name in ['src__video_core__texture_cache__texture_cache.cpp.o','t8_diag_switches.cpp.o']:
 row=next(r for r in s['objects']if r['member']==name);assert row['path']not in s['selected']['switch'];assert hashlib.sha256(subprocess.check_output([ar,'p',s['archive']['archive'],name])).hexdigest()==row['sha256']
for path,row in load(O/'producer/sources.json').items():assert hashlib.sha256(subprocess.check_output(G+['show','e2/t3350-closure:'+path])).hexdigest()==row['sha256'],path
symbols=subprocess.check_output([nm,'-g',str(O/'switch-nx2.elf')],text=True)
required=['lift_runtime_renderer_settings_snapshot','lift_scene_observe','lift_scene_result','lift_capture_mark_commit','r0p_closed_ok']
for name in required:assert any(line.split()[-2:]==['T',name]for line in symbols.splitlines()),name
(O/'required-symbols.txt').write_text('\n'.join(line for line in symbols.splitlines()if line.split()[-1]in required)+'\n')
evidence=[O/n for n in ['link-selection.json','dependency-gate.json','final-objects.json','objects.json','joint-spec.json','joint-result.json','bank-result.json','producer/sources.json','required-symbols.txt']]+[R/'out/t3342'/n for n in ['producer.json','joint-spec.json','joint-result.json','delivery.json']]+[R/'out/t3330/lifecycle'/n for n in ['results.json','artifacts.json','pins.json']]+[R/'out/t3344/tests.json',R/'out/t3348/bank.jsonl',R/'out/t3349/tests.json']
d.update(task='T3350',bank_inputs_match_final_blobs=True,repository_commit=subprocess.check_output(G+['rev-parse','e2/t3350-closure'],text=True).strip(),binary_source_commit=s['source_commit'],selection=str(O/'link-selection.json'),selection_sha256=sha(O/'link-selection.json'),evidence=[dict(path=str(p),sha256=sha(p))for p in evidence],complete=False,global_pass=False,bank=str(O/'bank-result.json'),bank_sha256=sha(O/'bank-result.json'),reader_result=str(O/'joint-result.json'),reader_result_sha256=sha(O/'joint-result.json'),ISA='PENDING_EXACT_NEW_SHA',review='PENDING_EXACT_NEW_SHA',previous_approval_transferred=False,full_session='NOT_OBSERVED_ON_DEVICE',acquisition_closed_in_bank=True,visual_evidence='Controlled fixture image and synthetic renderer replay; physical HUD/scene/scanout not observed',physical_context_complete=False,scene_ready=None,recompiled_consumers=[x['member']for x in load(O/'objects.json')['objects']],selected_backend_archive_member_sha256=backend['sha256'])
d['limits']=['PARTIAL_DIAGNOSTIC: inherited source-to-object attribution incomplete; accepted T3336 lift_threads header-declaration exception retained.','Eleven affected consumers rebuilt with final headers and compile receipts; source/blob identity checked.','Current joint producer executes real observer with controlled absent anchors; closure verified without accepting physical scene context.','T3342 OFF originals retained from separate same-root controlled bank, not a physical integral session.','13 lifecycle cases retained without producer rerun.','T3344 closure cases, T3348 settings phase bank and T3349 observation/error cases retained; their controlled inputs do not accredit physical settings or scene.']
d['pending']=['Corrections review and incremental ISA for exact new binary SHA','Physical HUD legibility/image evidence, scene/camera/save identity, Horizon semantics and real end-to-end OFF/joint/exit observation']
(O/'delivery.json').write_text(json.dumps(d,indent=2));print(json.dumps(dict(files=d['files'],acquisition_closed_in_bank=True,physical_context_complete=False,ISA=d['ISA'],review=d['review']),indent=2))

