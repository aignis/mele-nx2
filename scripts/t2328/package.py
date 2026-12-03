"""Bind every target object to generation, transformations and compiler receipt."""
from pathlib import Path
import subprocess,json,hashlib,sys,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2328-af-variant';C=R/'out/t2273-jump-metadata'
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-plan-runtime',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W))
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compute_receipt_digest
sys.path.insert(0,str(W/'scripts'));from cpu_abi import ABI_ID,tags
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2)+'\n')
g=read(O/'generation.json');sw=read(O/'corpus-receipt.json');th=read(O/'thor-corpus-receipt.json');t=read(O/'transforms.json');d=read(O/'dispatch-generation.json');linked=read(O/'thor-manifest.json');count=read(O/'emission-comparison.json')
assert g['generator_commit']=='59d35b1ab73177231cc789ef0fd2f7902054fdcc' and g['returncode']==0 and g['profiler'] is False
assert sha(linked['binary']['path'])==linked['binary']['sha256']
assert read(O/'qemu64.json')['status']=='PASS_FRESH_QEMU64' and read(O/'af-bank.json')['status']=='PASS_DIRECTED_BANK'
assert sw['object_count']==th['object_count']==466 and count['jump_table_sites_equal']==8300
for path,h in t['tools'].items():assert hashlib.sha256(subprocess.check_output(['git','-C',str(W),'show',t['game_commit']+':'+path])).hexdigest()==h
assert sha(C/'lift-host-thor-f3-t2273')=='7d26caaae3b0a36f91a644b5f702deae7396467ca70a1c5e69a31c1a9079743c'
assert len({x['name'] for x in sw['rows']})==466
assert {x['name']:x['source_sha256'] for x in sw['rows']}=={x['name']:x['source_sha256'] for x in th['rows']}
targets={}
for target,rows in [('switch',sw['rows']),('thor',th['rows'])]:
 members=[];support=[];preserved=0
 for row in rows+[x for x in th['support'] if x['target']==target]:
  obj=Path(row['object']);cr=Path(row['compile_receipt']);r=read(cr)
  assert sha(obj)==row['object_sha256']==r['object']['sha256'] and sha(cr)==row['compile_receipt_sha256']
  assert r['compile_returncode']==0 and r['receipt_digest_sha256']==compute_receipt_digest(r) and tags(obj)==[ABI_ID]
  s=r['sources'][0];assert s['sha256_before']==s['sha256_after']==sha(s['local_path'])
  new=O/'sources'/Path(s['local_path']).name
  if row in rows:
   assert sha(new)==row['source_sha256']==s['sha256_before']
   preserved+=bool(row.get('preserved_by_exact_source_and_object_hash'))
  envelope=dict(schema=1,generation_id=sha(O/'generation.json'),generator_commit=g['generator_commit'],target=target,member=row['name'],object_sha256=sha(obj),source_sha256=s['sha256_before'],new_equivalent_source=str(new) if row in rows else None,compiler_receipt=str(cr),compiler_receipt_sha256=sha(cr),compiler_receipt_digest_sha256=r['receipt_digest_sha256'],command=r['command'],toolchain=r['toolchain'],preserved_by_exact_source_object_hash=bool(row.get('preserved_by_exact_source_and_object_hash')),note='Compiler receipt unchanged; binding proves exact regenerated source equality for retained object, not recompilation with this generator.')
  dest=O/'bindings'/target/(row['name']+'.json');save(dest,envelope)
  item=dict(member=row['name'],path=str(obj),sha256=sha(obj),receipt=str(dest),receipt_sha256=sha(dest),source_sha256=s['sha256_before'],preserved=envelope['preserved_by_exact_source_object_hash'])
  (members if row in rows else support).append(item)
 assert len(members)==466 and len(support)==1
 targets[target]=dict(objects=members,support=support,object_count=466,preserved_objects=preserved,recompiled_objects=466-preserved,dispatch_entries=th['dispatch_entries'])
result=read(O/'result.json') if (O/'startup-proof.json').exists() else None
status='PASS_AF_VARIANT_THOR2_CPU_BANK' if result and result['status']=='PASS_AF_THOR2_MEASURED' else 'OFFLINE_GATES_PASS_THOR_PENDING'
manifest=dict(schema=1,task='T2328',status=status,generation_id=sha(O/'generation.json'),generator=dict(commit=g['generator_commit'],sources_manifest_sha256=sha(O/'generator-sources.json'),command=g['command'],configuration=dict(AF_liveness=True,PF_liveness=True,CF_OF_conservative=True,saved_CFG=True,profiler=False)),transformations=dict(game_commit=t['game_commit'],manifest=str(O/'transforms.json'),sha256=sha(O/'transforms.json'),dispatch_generation_sha256=sha(O/'dispatch-generation.json')),targets=targets,emission_comparison=count['totals'],jump_tables=8300,control_ELF_sha256=sha(C/'lift-host-thor-f3-t2273'),fresh_Thor_ELF=linked['binary'],gates=dict(quick_tests='PASS_ONCE',directed_AF_QEMU='PASS144x128_PER_MODE',fresh_corpus_QEMU64='PASS64',ABI='PASS466+dispatch_per_target',Thor_Normandy=result['status'] if result else 'PENDING',Switch_NRO='NOT_COMPOSED',physical='NOT_MEASURED'),evidence={n:dict(path=str(O/n),sha256=sha(O/n)) for n in ['generation.json','generator-sources.json','emission-comparison.json','af-bank.json','qemu64.json','corpus-receipt.json','thor-corpus-receipt.json','thor-manifest.json']},limits=['Static counts do not measure dynamic bridge weight.','AF candidate includes conservative PF restoration at mixed exits; not pureAF attribution.','Preserved objects retain their original compiler receipt and bind by exact new-source equality.','No NRO, upload or physical performance acceptance.'])
if result:manifest['Thor2']=dict(result_sha256=sha(O/'result.json'),comparison=read(O/'comparison.json'))
save(O/'delivery-manifest.json',manifest)
print(status,{k:(x['recompiled_objects'],x['preserved_objects']) for k,x in targets.items()},flush=True)
