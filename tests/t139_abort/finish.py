"""Persist diagnosis and the corrected101 result, then publish only this task."""
from pathlib import Path
import json,hashlib,gzip,shutil,subprocess,time,sys,os,traceback
ROOT=Path(__file__).resolve().parents[2];RESULT=Path('/home/icasula/e1-t139-delivery.json');SERVICE=Path('/home/icasula/e1-t139-service-result.json')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
try:
 while not SERVICE.exists():time.sleep(5)
 os.sched_setaffinity(0,{6,7})
 case=Path('/home/icasula/e1-t139-corrected101');b=json.loads((case/'run/101/result.json').read_text())
 original=Path('/home/icasula/e2-t135-combined/out/t135/qemu-run/five-seeds/101');diag=Path('/home/icasula/e1-t139-diagnosis')
 for p,h in json.loads((diag/'original-hashes.json').read_text()).items():assert sha(p)==h,('ORIGINAL_CHANGED',p)
 old=json.loads(Path('/home/icasula/e2-t135-combined/out/t135/host/build.json').read_text());new=json.loads(Path('/home/icasula/e1-t139-fixed-host/build.json').read_text())
 oldobjs={Path(x['path']).name:x['sha256'] for x in old['objects']};newobjs={Path(x['path']).name:x['sha256'] for x in new['objects']};changed=[k for k in newobjs if oldobjs.get(k)!=newobjs[k]];assert changed==['sw_gnm_driver.o'],changed
 dest=ROOT/'tests/t139_abort/evidence';dest.mkdir(exist_ok=False);manifest=[]
 def copy(src,rel):
  src=Path(src);target=dest/rel;target.parent.mkdir(parents=True,exist_ok=True)
  if src.suffix in ['.log','.jsonl','.c']:
   target=Path(str(target)+'.gz')
   with src.open('rb') as inp,target.open('wb') as raw,gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as out:shutil.copyfileobj(inp,out)
  else:shutil.copyfile(src,target)
  manifest.append(dict(source=str(src),source_sha256=sha(src),stored=str(target.relative_to(dest)),stored_sha256=sha(target)))
 for label,folder in [('original101',original),('negative',diag),('corrected101',case)]:
  for f in folder.rglob('*'):
   if f.is_file() and f.name!='poll.py':copy(f,Path(label)/f.relative_to(folder))
 for name in ['build.json','commands.json','compile.log','link.log','sw_gnm_driver.c']:copy(Path('/home/icasula/e1-t139-fixed-host')/name,Path('corrected-host')/name)
 copy('/home/icasula/e1-t139-corrected101-runner.log',Path('corrected101/runner.log'))
 result=dict(task='T139',status='PASS' if b['status']=='PASS' else 'FAIL',seed=101,ime_seconds=b['ime_seconds'],flips=b['flips'],guest_blocks=b['guest_blocks'],crashes=b['crashes'],changed_objects=changed,original_outputs_unchanged=True,cause='Stale copied GNM generator in T135 host build; missing unlock around PM4 commit violates render lock order, causing SIGABRT before watchdog stall.',correction='Regenerate and compile GNM with frozen current generator; reject cached hosts whose generator snapshot/provenance is stale or missing.',scope='Single101 diagnostic; this is not a five-seed combined NRO PASS. Exact production watchdog and IME/crash/CPU criteria retained.',T126_reference='f5382bcc',fixed_binary_sha256=new['binary_sha256'])
 (dest/'result.json').write_text(json.dumps(result,indent=2)+'\n');(dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 with Path('/home/icasula/e1-t139-publication.log').open('w') as log:
  for cmd in [['git','-C',str(ROOT),'add','--','tests/t139_abort','tests/t135_combined/build_host.py','tests/t135_combined/driver.py','tests/t135_combined/verify_host_sources.py'],['git','-C',str(ROOT),'commit','-m','T139 fix stale GNM host provenance; corrected101 '+result['status']],['git','-C',str(ROOT),'push','-u','origin','e1/t139-combined-abort']]:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
 commit=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip();RESULT.write_text(json.dumps(dict(commit=commit,result=result,evidence=str(dest)),indent=2)+'\n')
except BaseException:
 Path('/home/icasula/e1-t139-finish-error.json').write_text(json.dumps(dict(traceback=traceback.format_exc())))
 raise
