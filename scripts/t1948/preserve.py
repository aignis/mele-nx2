from pathlib import Path
import hashlib,json,subprocess,gzip,shutil,datetime
R=Path('V:/masseffect/me1-sw2');W=Path('V:/masseffect/wt-e1-native-compose');O=R/'out/t1951-thor-console-load';D=W/'out/t1951-thor-console-load';D.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
m=json.loads((O/'manifest.json').read_text());run=json.loads((O/'startup-proof.json').read_text());inv=json.loads((O/'save-inventory.json').read_text());test=json.loads((O/'test.json').read_text());rec=json.loads((O/'main-receipt.json').read_text())
assert test['status']=='PASS_QEMU' and rec['compile_returncode']==0
assert sha(O/'lift-host-thor133-t1951')==m['binary']['sha256']==run['binary_sha256']
assert sha(O/'main.o')==rec['object']['sha256']
checks=[]
for x in rec['sources']+rec['headers']:
 b=subprocess.check_output(['git','-C',str(W),'show',x['commit']+':'+x['git_path']]);actual=hashlib.sha256(b).hexdigest();assert actual==x['git_blob_sha256']==x['sha256_before']==x['sha256_after'];checks.append(dict(path=x['git_path'],commit=x['commit'],sha256=actual))
assert set(run['pad_masks'])<={'0x0','0x4000'}
assert len(m['corpus'])==466 and len(m['tables133'])==8
changes=[]
for x in inv['files']:
 assert sha(Path(inv['original_root'])/x['relative'])==x['sha256']==sha(Path(inv['working_root'])/x['relative'])
 p=O/'device/savedata-after'/x['relative'];changes.append(dict(path=x['relative'],before_sha256=x['sha256'],after_sha256=sha(p) if p.exists() else None))
assert all(x['before_sha256']==x['after_sha256'] for x in changes)
world=run.get('world_witness');success=any(x['eax']==1 for x in run.get('world_witnesses',[]))
match=bool(world and world['eax']==1 and world['valid'] and world['nodes'][-1]['name']=='MapNOR01')
metadata=[dict(kind=x['kind'],psf=x['psf'],saved_map_strings=x['saved_map_strings']) for x in inv['slots']]
assert all(any('MapNOR01' in s for s in x['saved_map_strings']) for x in metadata)
log=O/'device/startup.log'
with log.open('rb') as src,(O/'device/startup.log.gz').open('wb') as dst:
 with gzip.GzipFile(filename='',fileobj=dst,mode='wb',mtime=0,compresslevel=1) as z:shutil.copyfileobj(src,z)
with log.open('rb') as f:
 f.seek(max(0,log.stat().st_size-65536));tail=f.read().decode('utf-8','replace').splitlines()
cut_threads=[x for x in tail if x.startswith(('HOST_FLAG_FINAL','HOST_THREAD_STATE'))]
excerpt=run['witness_lines']+run['enum_lines']+run['pad_edges']+run['fatal_lines']+cut_threads
(O/'witness-excerpt.log').write_text('\n'.join(excerpt)+'\n')
record=dict(task='T1951',status='SUCCESS_WORLD_MATCH' if match else 'BOUNDED_NO_NORMANDY_RETURN',binary=m['binary'],reference_commit='5c7be91761e224069b64ce5c5207cb4826908cd8',source_commit=m['source_commit'],compile_blob_checks=checks,provenance='PARTIAL_DIAGNOSTIC; inherited objects retained by hash, not rebuilt',corpus_count=len(m['corpus']),table_count=len(m['tables133']),ret_probe=m['ret_probe'],success_return_observed=success,active_world=world,all_return_worlds=run.get('world_witnesses',[]),world_at_cut=[s for s in run['witness_lines'] if s.startswith('T1948_CUT')],save_metadata=metadata,comparison=dict(expected_root='MapNOR01',observed_root=world['nodes'][-1]['name'] if world and world['valid'] else None,match=bool(match)),neutral_release_observed=run.get('neutral_release_observed',False),start_utc=run['start_utc'],end_utc=run['end_utc'],watchdog_seconds=run['watchdog_seconds'],deadline_utc=run['deadline_utc'],returncode=run['returncode'],stop_reason=run['stop_reason'],pad_masks=run['pad_masks'],fatal_lines=run['fatal_lines'],originals_unchanged=True,save_files_unchanged=changes,trace=dict(path='device/startup.log.gz',sha256=sha(O/'device/startup.log.gz'),uncompressed_sha256=sha(log)),claims=dict(Normandy=bool(match),restored=bool(match),sampling=False,physical_Switch=False),limits=['One game attempt; entrymenu keeps CROSS enabled, only successful MapNOR01 disables it','No profile, renderer, NRO or alternative navigation','Opening NOR packages and TheWorld publication alone are not certification'])
record['cut_thread_states']=cut_threads
record['cut_success_flag_meaning']='T1948_CUT success_observed is the Normandy goal latch, not any successful guest return'
root=record['comparison']['observed_root']
record['comparison']['observed_package_in_saved_levels']=[dict(kind=x['kind'],matching_strings=[s for s in x['saved_map_strings'] if root and ('Level '+root+'.') in s]) for x in metadata]
(O/'delivery.json').write_text(json.dumps(record,indent=2)+'\n')
files=[p for p in O.iterdir() if p.suffix=='.json']+[O/'qemu.log',O/'witness-excerpt.log',O/'main-build.log']
for p in files:shutil.copyfile(p,D/p.name)
(D/'.gitattributes').write_bytes(b'* -text\n')
print(record['status']);print('\n'.join(run['witness_lines']));print('PRESERVED',len(files),'text artifacts')
