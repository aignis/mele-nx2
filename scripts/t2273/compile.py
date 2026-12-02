"""Resume only compilation from validated T2273 transformations, without replaying them."""
from pathlib import Path
import hashlib,json,subprocess,sys,os,shutil,concurrent.futures,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2273-jump-metadata';B=Path('/tmp/me1-build/t2273-switch')
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-plan-runtime',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W))
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sys.path.insert(0,str(W/'scripts'));from cpu_abi import require
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
g=json.loads((O/'generation.json').read_text());assert g['returncode']==0 and g['profiler'] is False
trans=json.loads((O/'transforms.json').read_text());assert trans['generator_manifest_sha256']==sha(O/'generation.json')
for x in trans['outputs']:assert sha(x['path'])==x['sha256']
prior={x['name']:x for x in json.loads((R/'out/t2256-f3-complete/corpus-receipt.json').read_text())['rows']}
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip();tool=W/'scripts/t2273/tag_abi.py'
assert sha(tool)==hashlib.sha256(subprocess.check_output(['git','-C',str(W),'show',commit+':scripts/t2273/tag_abi.py'])).hexdigest()
def compile_one(p):
 q=O/'sources'/p.name;obj=B/(p.stem+'.o');receipt=O/'compile-receipts'/(p.stem+'.json');prev=prior[obj.name]
 transform=dict(name='existing-CPU-ABI-tag',script=dict(local_path=str(tool),repo=str(W),commit=commit,git_path='scripts/t2273/tag_abi.py'),inputs=[dict(local_path=str(p)),dict(local_path=str(O/'transforms.json')),dict(local_path=str(O/'generation.json')),dict(local_path=str(W/'scripts/cpu_abi.py'),repo=str(W),commit=commit,git_path='scripts/cpu_abi.py')],outputs=[str(q)],command=['python3',str(tool),str(p),str(q)])
 subprocess.run(transform['command'],check=True)
 if sha(q)==prev['source_sha256']:
  assert sha(prev['source'])==sha(q) and sha(prev['object'])==prev['object_sha256'] and sha(prev['compile_receipt'])==prev['compile_receipt_sha256'];require([prev['object']])
  return dict(prev,preserved_by_exact_source_and_object_hash=True,equivalent_new_source=str(q),equivalent_new_source_sha256=sha(q))
 if receipt.exists():
  rec=json.loads(receipt.read_text());assert rec['compile_returncode']==0 and sha(obj)==rec['object']['sha256'] and rec['sources'][0]['sha256_before']==rec['sources'][0]['sha256_after']==sha(q)
 else:
  assert not obj.exists()
  cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-c','-mcpu=cortex-a78c+crypto',str(q),'-o',str(obj)]
  rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=cmd,source_repo=str(W),source_commit=commit,generated_sources=[str(q)],transform_specs=[transform]);(O/(p.stem+'.compile.log')).write_text(out+err);assert rc==0,(p,err[-2500:])
 require([obj]);dest=O/'objects'/obj.name
 if dest.exists():assert sha(dest)==sha(obj)
 else:shutil.copyfile(obj,dest)
 return dict(name=obj.name,source=str(q),source_sha256=sha(q),object=str(dest),object_sha256=sha(dest),compile_receipt=str(receipt),compile_receipt_sha256=sha(receipt),fresh_assembly=True)
inputs=sorted((O/'noflagm2').glob('*.s'));assert len(inputs)==466
with concurrent.futures.ThreadPoolExecutor(4) as pool:rows=list(pool.map(compile_one,inputs))
(O/'corpus.rsp').write_text('\n'.join(x['object'] for x in rows)+'\n')
(O/'corpus-receipt.json').write_text(json.dumps(dict(task='T2273',status='COMPOSED_FUNCTIONAL_QEMU_PENDING',generator_commit=g['generator_commit'],rows=rows,object_count=466,historical_object_fallback=False,profiler=False,preserved_objects=sum(x.get('preserved_by_exact_source_and_object_hash',False) for x in rows),generation_manifest_sha256=sha(O/'generation.json'),transforms_manifest_sha256=sha(O/'transforms.json'),utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2)+'\n')
print('PASS_SWITCH_CORPUS_466 preserved',sum(x.get('preserved_by_exact_source_and_object_hash',False) for x in rows),flush=True)
