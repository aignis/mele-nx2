#!/usr/bin/env python3
"""After E1 releases its batch, finish the exact ABI link with bounded memory."""
from pathlib import Path
import argparse,copy,fcntl,json,os,resource,signal,subprocess,sys,time
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'scripts'));import e2_abi_inventory as abi;import t49_switch_link_control as link
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--abi',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--after-e1-batch',type=Path,required=True);p.add_argument('--memory-mib',type=int,default=3072);a=p.parse_args();os.environ['PATH']='/opt/devkitpro/devkitA64/bin:/opt/devkitpro/tools/bin:'+os.environ['PATH'];os.environ['DEVKITPRO']='/opt/devkitpro';os.environ['DEVKITA64']='/opt/devkitpro/devkitA64';os.environ['MALLOC_ARENA_MAX']='2';resource.setrlimit(resource.RLIMIT_AS,(a.memory_mib*1024**2,a.memory_mib*1024**2));o=a.abi;o.mkdir(exist_ok=True);(o/'finalizer-pid').write_text(str(os.getpid())+'\n')
def state(status,**extra):abi.save(o/'finalizer-state.json',{'pid':os.getpid(),'status':status,'E1_batch':str(a.after_e1_batch),'memory_limit_mib':a.memory_mib,**extra});print(status,flush=True)
def qemus():
 result=[]
 for p in Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:cmd=(p/'cmdline').read_bytes().split(b'\0')[0]
  except OSError:continue
  if Path(os.fsdecode(cmd)).name.startswith('qemu-'):result.append(int(p.name))
 return result
pinned_candidate=json.loads(a.candidate.read_text());abi.require(pinned_candidate['nro_sha256']=='52169a0fb98de9b5089e877fbd541d630086c01d8e0028baac339cb6e6911794','UNEXPECTED_CANDIDATE')
state('WAITING_E1_BATCH_RELEASE');deadline=time.monotonic()+6*3600;guard=None
while time.monotonic()<deadline:
 if (a.after_e1_batch/'summary.json').exists() and (a.after_e1_batch/'reservation-release.json').exists() and not qemus():
  probe=open('/home/icasula/qemu-bank.lock','r+')
  try:
   fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB);probe.seek(0);previous=json.load(probe)
   if previous.get('owner') is None and previous.get('status')=='released' and not qemus():guard=probe;break
   fcntl.flock(probe,fcntl.LOCK_UN);probe.close()
  except (BlockingIOError,json.JSONDecodeError):probe.close()
 time.sleep(30)
if guard is None:state('WAIT_TIMEOUT');raise SystemExit(1)
try:
 guard.seek(0);guard.truncate();json.dump({'owner':'E2 T101 ABI','pid':os.getpid(),'phase':'bounded auxiliary relink after E1 batch','output':str(o)},guard);guard.flush();os.fsync(guard.fileno());state('FINAL_RELINK_RUNNING')
 candidate=json.loads(a.candidate.read_text());abi.require(all(candidate[k]==pinned_candidate[k] for k in ['target','nro','nro_sha256','elf','elf_sha256','library','library_sha256']),'CANDIDATE_CHANGED_WHILE_WAITING');recipe=json.loads((o/'link-recipe.json').read_text());original_raw=a.root/'runtime/switch'/(candidate['target']+'.elf')
 # --nx-module-name derives a loadable name from the output basename. Preserve
 # the candidate basename in E2's own directory to keep the exact ELF identity.
 raw_path=o/'relinked'/original_raw.name;raw_path.parent.mkdir(exist_ok=True)
 recipe['command'][recipe['command'].index('-o')+1]=str(raw_path);recipe['elf']=str(raw_path)
 if '-Wl,--no-keep-memory' not in recipe['command']:recipe['command'].insert(1,'-Wl,--no-keep-memory')
 abi.save(o/'bounded-link-recipe.json',recipe);cat=abi.capture_link(recipe,str(o/'link-catalog.json'));abi.require(abi.sha(raw_path)==abi.sha(original_raw),'AUXILIARY_LINK_NOT_BYTE_IDENTICAL')
 post={'command':['python3',str(a.root/'scripts/patch_replay_libgcc.py'),str(raw_path),str(o/'final.elf')],'cwd':recipe['cwd']};abi.transform(post,raw_path,o/'final.elf',o/'postlink-transform.json');abi.require(abi.sha(o/'final.elf')==candidate['elf_sha256'],'FINAL_ELF_NOT_BYTE_IDENTICAL');abi.require(abi.sha(candidate['nro'])==candidate['nro_sha256'],'NRO_CHANGED')
 manifest=json.loads((a.root/'dist'/(candidate['target']+'.build.json')).read_text());manifest['elf']['path']=str(o/'final.elf');abi.save(o/'exact-build-manifest.json',manifest);result=abi.finalize(cat,json.loads((o/'registry.json').read_text()),json.loads((o/'final-layouts.json').read_text()),manifest,[json.loads((o/'postlink-transform.json').read_text())]);abi.save(o/'final-verification.json',result)
 control=link.control(o/'final-verification.json',o/'link-catalog.json',json.loads((r/'tests/t101_multicore/link-policy.json').read_text()));control['legacy_native_composition']=control['native_composition'];control['native_composition']='T100_NATIVE_EXPERIMENT_WITH_WRITERS_DEFERRED_BY_DECISION_637';control['native_ownership_safety_validated']=False;abi.save(o/'selected-provider-control.json',control);batch=json.loads((a.after_e1_batch/'summary.json').read_text());state('FINAL_ABI_PASS',build_id=manifest['build_id'],nro=manifest['nro'],elf=manifest['elf'],E1_batch_status=batch['status'],E1_ime_passes=batch.get('ime_passes'),scope='ABI and provider gate passed; candidate readiness additionally requires E1 5/5 and single review.')
except BaseException as error:
 state('FINAL_ABI_FAILED',error=str(error));raise
finally:
 guard.seek(0);guard.truncate();json.dump({**previous,'owner':None,'status':'released','previous_owner':'E2 T101 ABI','pid':None,'output':str(o)},guard);guard.flush();os.fsync(guard.fileno());fcntl.flock(guard,fcntl.LOCK_UN);guard.close()
