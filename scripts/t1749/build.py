"""Rebuild only effective 133 renderer target TUs, without source or flag edits."""
from pathlib import Path
import sys,json,hashlib,subprocess,tarfile,io,time,importlib.util
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/renderer-lab/baseline';W=Path('/tmp/me1-build/t1749-baseline');W.mkdir(parents=True,exist_ok=True)
repo=sys.argv[1];commit=sys.argv[2];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
A='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';base=R/'out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a';assert sha(base)=='1bd38d9098b9bd60d4c29809362b3e9509833eef2ef61ae57510741241a5f671'
j=json.loads((O/'inputs.json').read_text());files=j['files'];oids={}
for line in subprocess.check_output(['git','-C',repo,'ls-tree','-r',commit,'scripts/t1749/frozen']).decode().splitlines():
 meta,path=line.split('\t');oids[path]=meta.split()[2]
# A single Git archive supplies exactly the committed blob bytes. Cache changes
# only retrieval cost; the standard wrapper still performs all before/after checks.
archive=subprocess.check_output(['git','-C',repo,'archive',commit,'scripts/t1749/frozen']);cache={}
with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
 for m in tar:
  if m.isfile():cache[m.name]=(oids[m.name],hashlib.sha256(tar.extractfile(m).read()).hexdigest())
spec=importlib.util.spec_from_file_location('receipt',O/'compile_with_receipt.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
orig=mod._git_blob_info
def cached(repo_,commit_,path):
 return cache[path] if commit_==commit and path in cache else orig(repo_,commit_,path)
mod._git_blob_info=cached
for f in files.values():
 assert sha(Path(f['path']))==f['sha256'],f['path']
 if f['project']:assert cache[f['git_path']][1]==f['sha256'],f['path']
receipts=O/'compile-receipts';receipts.mkdir(exist_ok=True);results=[];start=time.time()
for row in j['units']:
 name=row['member'];reference=subprocess.check_output([A,'p',str(base),name]);assert hashlib.sha256(reference).hexdigest()==row['expected_sha256'],name
 cmd=row['command'].copy();obj=W/name;dep=W/(name+'.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 sources=[];headers=[];local=[]
 for key in row['dependencies']:
  f=files[key]
  if f['project']:(sources if key==row['source'] else headers).append((f['git_path'],key))
  else:local.append(key)
 if (receipts/(name+'.json')).exists():
  receipt=json.loads((receipts/(name+'.json')).read_text());rc=receipt['compile_returncode'];stdout='';stderr='';assert receipt['command']==cmd and receipt['object']['sha256']==sha(obj)
 else:
  receipt,rc,stdout,stderr=mod.compile_with_receipt(object_path=str(obj),object_name=name,receipt_path=str(receipts/(name+'.json')),command=cmd,source_repo=repo,source_commit=commit,sources=sources,headers=headers,local_headers=local,depfile=str(dep),depfile_repo_root='/tmp/t1749-no-auto-map')
 (W/(name+'.log')).write_text(stdout+stderr)
 if rc:raise RuntimeError('Compile failed '+name)
 for e in receipt['sources']+receipt['headers']:
  assert e['sha256_before']==e['sha256_after']==sha(Path(e['local_path'])),e
  if e['origin']=='git':assert e['git_blob_sha256']==e['sha256_before'],e
 actual={str(Path(x).resolve()) for x in mod.parse_depfile(str(dep))};expected={str(Path(x).resolve()) for x in row['dependencies']};assert actual==expected,(name,actual-expected,expected-actual)
 h=sha(obj);same=h==row['expected_sha256'];results.append(dict(member=name,sha256=h,expected_sha256=row['expected_sha256'],byte_identical=same,receipt=str((receipts/(name+'.json')).relative_to(R)),dependency_count=len(actual),command_changes_only=['-o','-MF']))
 print(name,'IDENTICAL' if same else 'DIFFERENT',flush=True)
 report=dict(task='T1749',status='in_progress',source_commit=commit,source_repo=repo,reference_archive=str(base.relative_to(R)),reference_archive_sha256=sha(base),results=results,ready=False,seconds=time.time()-start)
 (O.parent/'source-baseline.json').write_text(json.dumps(report,indent=2))
report['compile_duration_total_s']=sum(json.loads((receipts/(r['member']+'.json')).read_text())['duration_s'] for r in results)
report['recipe_corrections']=[dict(member='exit_hooks.cpp.o',historical_sha256='5d7ba6ee88d8cf9ce2e3838d1e99542b156f5ef2926577a72ccacdab422e7360',effective_sha256='24520af6c97ea0090835fe7ae38609f9ab219ce7038114d3bb4276125a9f090c',recipe='out/t1404-abort-chain/native/1-command.json',source_sha256='5939e33a9349d44b9ea725d4c88d430d2262a724bc402744ee2bd750376e3dc4',reason='T1408 corrected abort chain supersedes merged historical member')]
report.update(status='PASS_IDENTICAL' if all(x['byte_identical'] for x in results) else 'MISMATCH_DO_NOT_TOGGLE',ready=all(x['byte_identical'] for x in results),target_count=15,full_library_rebuild=False,toggles='postponed',savings=dict(diagnostic_ms=None,speedup_percent=None,gate_5pct_accredited=False),limits=['Reproducibility only; no physical game stability or savings proof','No toggle approved; VA guard OFF/ON/OFF live resources still required','No integration link, NRO, ISA or startup-dossier claimed'])
(O.parent/'source-baseline.json').write_text(json.dumps(report,indent=2));print(report['status'],len(results),flush=True)
