#!/usr/bin/env python3
"""Seal the exact combined13 ABI link with bounded memory; preserve the QEMU reservation."""
from pathlib import Path
import argparse,copy,fcntl,json,os,resource,signal,subprocess,sys,time
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'scripts'));import e2_abi_inventory as abi;import t49_switch_link_control as link
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--abi',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--memory-mib',type=int,default=3072);a=p.parse_args();os.environ['PATH']='/opt/devkitpro/devkitA64/bin:/opt/devkitpro/tools/bin:'+os.environ['PATH'];os.environ['DEVKITPRO']='/opt/devkitpro';os.environ['DEVKITA64']='/opt/devkitpro/devkitA64';os.environ['MALLOC_ARENA_MAX']='2';resource.setrlimit(resource.RLIMIT_AS,(a.memory_mib*1024**2,a.memory_mib*1024**2));o=a.abi;o.mkdir(exist_ok=True);(o/'finalizer-pid').write_text(str(os.getpid())+'\n')
def state(status,**extra):abi.save(o/'finalizer-state.json',{'pid':os.getpid(),'status':status,'memory_limit_mib':a.memory_mib,**extra});print(status,flush=True)
def qemus():
 result=[]
 for p in Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:cmd=(p/'cmdline').read_bytes().split(b'\0')[0]
  except OSError:continue
  if Path(os.fsdecode(cmd)).name.startswith('qemu-'):result.append(int(p.name))
 return result
pinned_candidate=json.loads(a.candidate.read_text());state('FINAL_RELINK_PREPARING')
try:
 state('FINAL_RELINK_RUNNING')
 candidate=json.loads(a.candidate.read_text());abi.require(all(candidate[k]==pinned_candidate[k] for k in ['target','nro','nro_sha256','elf','elf_sha256','library','library_sha256']),'CANDIDATE_CHANGED_WHILE_WAITING');recipe=json.loads((o/'link-recipe.json').read_text());original_raw=a.root/'runtime/switch'/(candidate['target']+'.elf')
 # --nx-module-name derives a loadable name from the output basename. Preserve
 # the candidate basename in E2's own directory to keep the exact ELF identity.
 raw_path=o/'relinked'/original_raw.name;raw_path.parent.mkdir(exist_ok=True)
 recipe['command'][recipe['command'].index('-o')+1]=str(raw_path);recipe['elf']=str(raw_path)
 if '-Wl,--no-keep-memory' not in recipe['command']:recipe['command'].insert(1,'-Wl,--no-keep-memory')
 abi.save(o/'bounded-link-recipe.json',recipe);cat=abi.capture_link(recipe,str(o/'link-catalog.json'));abi.require(abi.sha(raw_path)==abi.sha(original_raw),'AUXILIARY_LINK_NOT_BYTE_IDENTICAL')
 post={'command':['python3',str(a.root/'scripts/patch_replay_libgcc.py'),str(raw_path),str(o/'final.elf')],'cwd':recipe['cwd']};abi.transform(post,raw_path,o/'final.elf',o/'postlink-transform.json');abi.require(abi.sha(o/'final.elf')==candidate['elf_sha256'],'FINAL_ELF_NOT_BYTE_IDENTICAL');abi.require(abi.sha(candidate['nro'])==candidate['nro_sha256'],'NRO_CHANGED')
 manifest=json.loads((a.root/'dist'/(candidate['target']+'.build.json')).read_text());manifest['elf']['path']=str(o/'final.elf');abi.save(o/'exact-build-manifest.json',manifest);result=abi.finalize(cat,json.loads((o/'registry.json').read_text()),json.loads((o/'final-layouts.json').read_text()),manifest,[json.loads((o/'postlink-transform.json').read_text())]);abi.save(o/'final-verification.json',result)
 control=link.control(o/'final-verification.json',o/'link-catalog.json',json.loads((r/'tests/t135_combined/link-policy.json').read_text()));control['legacy_native_composition']=control['native_composition'];control['native_composition']='T135_COMBINED_NATIVE_WITH_WRITERS_DEFERRED_BY_DECISION_637';control['native_ownership_safety_validated']=False;abi.save(o/'selected-provider-control.json',control);state('FINAL_ABI_PASS',build_id=manifest['build_id'],nro=manifest['nro'],elf=manifest['elf'],scope='Exact combined13 ABI/providers closed. Five fresh seeds and single review remain required.')
except BaseException as error:
 state('FINAL_ABI_FAILED',error=str(error));raise
