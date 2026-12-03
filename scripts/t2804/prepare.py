"""Read-only composition preflight: no archive mutation or link supported."""
from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2804';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)]
def git(*a):return subprocess.check_output(G+list(a))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
BASE='1322890a6d28708e1c55879b2825b3227c39711c';CAND='39084382ebf87db55d941b2d379ae55a6aa4e1c3';DELIVERY='2b9326b8f05c92619285d8f08bd6c7ac80719876'
r=read(R/'out/t2798/recipe.json');m=read(R/'out/t2798/objects.json');b=read(R/'out/t2769/receipt.json')
assert r['source_commit']==m['source_commit']==CAND
changed=git('diff','--name-only',BASE,CAND,'--','renderer').decode().splitlines()
assert len(changed)==5 and sum(p.endswith('.h') for p in changed)==1
assert next(p for p in changed if p.endswith('.h')).endswith('/t2798_gpu_ops.h')
# Entire renderer tree comparison establishes public headers/layout definitions unchanged.
headers=git('ls-tree','-r','--name-only',BASE,'renderer').decode().splitlines()
headers=[p for p in headers if p.endswith(('.h','.hpp','.inl'))]
assert not any(p in changed for p in headers)
deps={};project={};receipts=[];compiled_inputs={}
for row in m['objects']:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 c=read(row['receipt']);assert c['compile_returncode']==0 and c['object']['sha256']==row['sha256'] and not c['transformations']
 assert '-DME1_HOST_IMPORT_BUFFERS=1' in c['command']
 for e in c['sources']+c['headers']:
  assert e['origin']=='git',e
  compiled_inputs[e['local_path']]=e['sha256_after']
  raw=git('show',e['commit']+':'+e['git_path'])
  assert hashlib.sha256(raw).hexdigest()==e['git_blob_sha256']==e['sha256_before']==e['sha256_after']
  if e['git_path'].startswith('renderer/'):
   assert e['commit']==CAND
   assert raw==git('show',(CAND if e['git_path'] in changed else BASE)+':'+e['git_path'])
   project[e['git_path']]=e['git_blob_sha256']
 d=read(row['path']+'.dependencies.json')
 for p,h in d.items():
  assert p not in deps or deps[p]==h,p
  deps[p]=h
 receipts.append(dict(path=row['receipt'],sha256=row['receipt_sha256']))
# Dependency snapshots include external headers; verify bytes and cross-TU consistency.
for p,h in deps.items():
 if Path(p).exists():assert sha(p)==h,p
 else:assert compiled_inputs.get(p)==h,p
archive=next(p for p in b['selected'] if 'libvideocore' in p)
assert sha(archive)==b['selected'][archive]
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
members=subprocess.check_output([ar,'t',archive],text=True).splitlines();assert len(members)==len(set(members))
repl={x['member']:x for x in m['objects']};assert len(repl)==4 and set(repl)<=set(members)
member_manifest={}
for name in members:
 data=subprocess.check_output([ar,'p',archive,name]);h=hashlib.sha256(data).hexdigest()
 member_manifest[name]=dict(baseline_sha256=h,selected_sha256=repl[name]['sha256'] if name in repl else h,replacement=repl[name]['path'] if name in repl else None)
for p,h in b['selected'].items():assert sha(p)==h,p
patch=git('diff',BASE,CAND,'--','renderer');(O/'gpu-only.patch').write_bytes(patch)
scheduler=git('show',CAND+':renderer/base133/layers/10/vk_scheduler.cpp').decode()
assert "n==2 && bytes[0]=='1'" in scheduler and 'IsFree(slot.ticket)' in scheduler
rec=dict(task='T2804',status='RECIPE_PREPARED_NO_LINK_DRIVER_UNVERIFIED',delivery_commit=DELIVERY,source_commit=CAND,accepted_source=BASE,base_recipe_sha256=sha(R/'out/t2769/receipt.json'),original_selected=b['selected'],archive=archive,archive_sha256=sha(archive),archive_member_count=len(members),replaced_members=4,retained_members=len(members)-4,members=member_manifest,compile_receipts=receipts,recipe_sha256=sha(R/'out/t2798/recipe.json'),objects_sha256=sha(R/'out/t2798/objects.json'),project_inputs=project,dependency_count=len(deps),dependencies=deps,unchanged_renderer_header_paths=len(headers),public_layout_headers_unchanged=True,layout_scope='Whole renderer tree identical to accepted baseline except four cpp and new private diagnostic header; TimestampRing is TU-local; no public class layout changed. Historical archive provenance is retained by hash, not newly accredited.',source_patch='out/t2804/gpu-only.patch',source_patch_sha256=sha(O/'gpu-only.patch'),default='OFF; exact sdmc:/me1-gpu-copy-diag.cfg bytes 31 0a before renderer construction only',driver='V1 libouncevk retained by base input hash; host import and VA source paths unchanged; physical timestamp probe pending',limitations=r['limits'],T2796='Existing timestamps collected after completed ticket; no new steady-state waits. Intervals need not be exclusive or additive.',instructions='After separate review/authorization: copy accepted archive to task output, replace exactly four named members, preserve remaining members and all other 537 link inputs including V1 driver. No link authorized now.',link_executed=False,renderer_integrated=False)
rec['retired_compile_paths_verified_via_git_receipts']=[p for p in deps if not Path(p).exists()]
(O/'receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
print('PASS recipe',len(members),'members; headers',len(headers),'dependencies',len(deps),'replacements',len(repl))


