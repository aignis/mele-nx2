"""Bind proof and originals; preserve one bounded attempt without starting another."""
from pathlib import Path
import hashlib,json,gzip,re,subprocess,datetime,shutil
R=Path('V:/masseffect/me1-sw2');W=Path('V:/masseffect/wt-e1-native-compose');O=R/'out/t1943-thor-console-load';D=W/'out/t1943-thor-console-load'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((O/'manifest.json').read_text());run=json.loads((O/'startup-proof.json').read_text());inv=json.loads((O/'save-inventory.json').read_text())
assert sha(O/'lift-host-thor133-t1943')==m['binary']['sha256']==run['binary_sha256']
assert run['originals_unchanged'] and run['local_working_seed_unchanged']
for x in inv['files']:assert sha(Path(inv['original_root'])/x['relative'])==x['sha256']
assert set(run['pad_masks'])<={'0x0','0x4000'}
assert any('manual=1 autosave=1' in x and 'script=permitted' in x for x in run['enum_lines'])
checks=[]
for n in ['main','platform']:
 rec=json.loads((O/(n+'-receipt.json')).read_text());assert rec['compile_returncode']==0 and sha(O/(n+'.o'))==rec['object']['sha256']
 for x in rec['sources']+rec['headers']:
  blob=subprocess.check_output(['git','-C',str(W),'show',x['commit']+':'+x['git_path']]);actual=hashlib.sha256(blob).hexdigest();assert actual==x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
  checks.append(dict(path=x['git_path'],commit=x['commit'],sha256=actual))
log=O/'device/startup.log'
with (O/'device/startup.log.gz').open('wb') as f:
 with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0) as g:
  with log.open('rb') as src:shutil.copyfileobj(src,g)
save_files=[x for x in run['file_lines'] if 'savedata0' in x or '.ps4sav' in x]
map_requests=[x for x in run['file_lines'] if 'BIOA_NOR' in x or 'MapNOR' in x]
search=run['savedata_lines'];excerpt=run['enum_lines']+search+save_files+map_requests+run['pad_edges']+run['fatal_lines']
(O/'startup-excerpt.log').write_text('\n'.join(excerpt)+'\n')
after=O/'device/savedata-after';changes=[]
for x in inv['files']:
 p=after/x['relative'];changes.append(dict(path=x['relative'],before_sha256=x['sha256'],after_sha256=sha(p) if p.exists() else None))
assessment=json.loads((O/'restore-assessment.json').read_text())
record=dict(task='T1943',status='SAVE_READS_VERIFIED_RESTORE_STATE_UNOBSERVED',restore_assessment_sha256=sha(O/'restore-assessment.json'),ELF=m['binary'],source_blob_checks=checks,compile_manifest_sha256=sha(O/'manifest.json'),startup_proof_sha256=sha(O/'startup-proof.json'),inventory_sha256=sha(O/'save-inventory.json'),QEMU_test_sha256=sha(O/'enum-test.json'),provider_counts=m['provider_counts'],corpus_count=len(m['corpus']),table_count=len(m['tables133']),LR16=m['provider_substitutions'],savedata_calls=search,save_files=save_files,map_requests=map_requests,pad_edges=run['pad_edges'],pad_masks=run['pad_masks'],fatal_lines=run['fatal_lines'],start_utc=run['start_utc'],end_utc=run['end_utc'],deadline_utc=run['deadline_utc'],stop_reason=run['stop_reason'],returncode=run['returncode'],originals_unchanged=True,working_copy_hashes_after=changes,trace=dict(path='device/startup.log.gz',sha256=sha(O/'device/startup.log.gz'),uncompressed_sha256=sha(log)),claims=dict(Normandy=False,restored=False,sampling=False),limits=['Saved metadata is not observed guest map state','File requests and SubmitFlip alone do not prove restoration','No alternative route, new game or dialogue response was requested by the runner','No further device attempt after this bounded run'])
(O/'delivery.json').write_text(json.dumps(record,indent=2)+'\n')
D.mkdir(exist_ok=True);(D/'.gitattributes').write_bytes(b'* -text whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol\n')
files=[p for p in O.iterdir() if p.suffix in ['.json','.jsonl']]+[O/x for x in ['main-build.log','platform-build.log','enum-positive.log','enum-negative.log','startup-excerpt.log']]
for p in files:shutil.copyfile(p,D/p.name);assert sha(p)==sha(D/p.name)
print('PRESERVED',len(files),'text artifacts;',len(save_files),'save file requests;',len(map_requests),'Normandy map requests')
