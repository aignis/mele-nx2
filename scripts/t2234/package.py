"""Package only the accredited trace closure; no final NRO link."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2234-trace-switch'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
s=(W/'scripts/t2142/package.py').read_text();ns={'dig':lambda b:hashlib.sha256(b).hexdigest()};exec(s[s.index('def members('):s.index('a=read(W/')],ns);members=ns['members']
r=read(O/'recipe.json');objs=read(O/'objects.json');cl=read(O/'closure.json');assert objs['complete']
assert set(cl['affected_members'])=={x['member'] for x in objs['objects']}
frozen=read(W/'metadata/tasks/T2190/recipe.json');before={}
for x in frozen['inputs']['switch']:
 assert sha(x['path'])==x['sha256'],x['path'];before[x['path']]=x['sha256']
base=R/'out/t2181-f2/libvideocore-f2.a';a=members(base);chosen={}
for x in objs['objects']:
 assert sha(x['path'])==x['sha256'] and sha(x['receipt'])==x['receipt_sha256']
 rec=read(x['receipt']);assert rec['compile_returncode']==0 and rec['object']['sha256']==x['sha256']
 assert '-DT2217_TRACE=1' in rec['command']
 assert all(y['git_blob_sha256']==y['sha256_before']==y['sha256_after'] for y in rec['sources']+rec['headers'])
 chosen[x['member']]=x['path']
assert set(chosen)<=set(a)
out=O/'libvideocore-thread-trace.a';assert not out.exists(),'Refuse overwrite'
shutil.copy2(base,out);subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(out),*chosen.values()],check=True)
b=members(out);assert list(a)==list(b) and len(b)==187
for n,h in b.items():assert h==(sha(chosen[n]) if n in chosen else a[n])
for p,h in before.items():assert sha(p)==h,p
contract=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',r['source_commit']+':metadata/t2217/contract.json'])
assert hashlib.sha256(contract).hexdigest()==r['contract_sha256']
e3='fcffee020cdeef9d2a29374c87bf18247bc1aa45'
paths=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'diff','--name-only','83b78f21',e3],text=True).splitlines()
blobs=[]
for p in paths:
 c=['git','--git-dir='+str(R/'.git'),'show'];old=subprocess.check_output(c+[e3+':'+p]);new=subprocess.check_output(c+[r['source_commit']+':'+p]);assert old==new,p;blobs.append(dict(path=p,sha256=hashlib.sha256(old).hexdigest()))
receipt=dict(task='T2234',status='PASS_SWITCH_CLOSURE_ONLY_NO_NRO',source_commit=r['source_commit'],compile_remote=r['compile_remote'],E3_commit=e3,imported_blobs=blobs,contract_sha256=r['contract_sha256'],effective_header_sha256=hashlib.sha256(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',r['source_commit']+':renderer/base133/layers/01/t2217_trace.h'])).hexdigest(),runtime_partial_commit='1ac14c4dd676fc0e3432e127eebebd4a82410dc3',ABI='v2 Event64 status11 Stop; historical contract JSON v1 superseded by source, final E3 contract pending',reference_commit=frozen['base_commit'],reference_archive_sha256=sha(base),archive=dict(path=str(out.relative_to(R)),sha256=sha(out),members=len(b)),scanned_members=cl['inherited_full_scan']['scanned'],refreshed_dependency_scans=cl['scanned'],rebuilt_members=len(chosen),preserved_members=len(b)-len(chosen),objects=objs['objects'],members=[dict(member=n,sha256=h,previous_sha256=a[n],rebuilt=n in chosen) for n,h in b.items()],frozen_link_inputs_verified=len(before),recipe_sha256=sha(O/'recipe.json'),closure_sha256=sha(O/'closure.json'),link=False,qemu='PENDING_FINAL_E1_RUNTIME',check_nro='PENDING_FINAL_LINK',ISA='PENDING_CANDIDATE',review='PENDING_CANDIDATE',physical='PENDING_OFF_ON_OFF',limits=['Old F2 corpus/runtime and other link inputs retained by hash; historical provenance gaps remain.','No NRO validation or all-thread runtime coverage claimed; E1 still required.','Uniform T2217_TRACE=1 on all affected header consumers; unrebuilt members have no changed-header dependency.','Capture uses ABI v2 reusable ring and Stop; physical OFF/ON/OFF uses separate runs.'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
for p in [O/'receipt.json',W/'metadata/tasks/T2234/receipt.json']:
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({k:receipt[k] for k in ['status','archive','scanned_members','rebuilt_members','preserved_members','frozen_link_inputs_verified']}))
