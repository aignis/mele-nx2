"""Reuse all 465 verified fresh objects; compile only the synthetic member."""
from pathlib import Path
import hashlib,json,subprocess,sys,os,shutil,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');P=R/'out/t2249-f3-abi2';O=R/'out/t2256-f3-complete';B=Path('/tmp/me1-build/t2256');B.mkdir(parents=True,exist_ok=True)
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-plan-runtime',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W))
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sys.path.insert(0,str(W/'scripts'));from cpu_abi import tags,ABI_ID
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
g=json.loads((P/'generation.json').read_text());assert g['returncode']==0 and g['profiler'] is False
trans=json.loads((P/'transforms.json').read_text());rows=[]
for n in range(465):
 name=f'code_{n:03}';receipt=P/'compile-receipts'/(name+'.json');rec=json.loads(receipt.read_text());obj=P/'objects'/(name+'.o');src=P/'sources'/(name+'.s')
 assert rec['compile_returncode']==0 and sha(obj)==rec['object']['sha256'];assert len(rec['sources'])==1
 assert sha(src)==rec['sources'][0]['sha256_before']==rec['sources'][0]['sha256_after'];assert tags(obj)==[ABI_ID]
 rows.append(dict(name=obj.name,source=str(src),source_sha256=sha(src),object=str(obj),object_sha256=sha(obj),compile_receipt=str(receipt),compile_receipt_sha256=sha(receipt),fresh_assembly=True,origin_task='T2249',recompiled_in_T2256=False))
assert len(rows)==465
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD']).decode().strip();tool=W/'scripts/t2256/preserve_note.py';blob=subprocess.check_output(['git','-C',str(W),'show',commit+':scripts/t2256/preserve_note.py']);assert tool.read_bytes().replace(b'\r\n',b'\n')==blob;tool.write_bytes(blob)
(O/'sources').mkdir(exist_ok=True);source=P/'noflagm2/guest_modules_synth.s';q=O/'sources/guest_modules_synth.s';obj=B/'guest_modules_synth.o';assert not obj.exists();receipt=O/'guest_modules_synth.compile.json'
spec=dict(name='preserve-existing-single-synthetic-ABI2',script=dict(local_path=str(tool),repo=str(W),commit=commit,git_path='scripts/t2256/preserve_note.py'),inputs=[dict(local_path=str(source)),dict(local_path=str(P/'transforms.json')),dict(local_path=str(P/'generation.json'))],outputs=[str(q)],command=['python3',str(tool),str(source),str(q)])
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-c','-mcpu=cortex-a78c+crypto',str(q),'-o',str(obj)]
r,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=cmd,source_repo=str(W),source_commit=commit,generated_sources=[str(q)],transform_specs=[spec]);(O/'synthetic.compile.log').write_text(out+err);assert rc==0,err
assert sha(q)==sha(source) and tags(obj)==[ABI_ID]
dest=O/'guest_modules_synth.o';shutil.copyfile(obj,dest);rows.append(dict(name=dest.name,source=str(q),source_sha256=sha(q),object=str(dest),object_sha256=sha(dest),compile_receipt=str(receipt),compile_receipt_sha256=sha(receipt),fresh_assembly=True,origin_task='T2256',recompiled_in_T2256=True))
assert len(rows)==466 and {x['name'] for x in rows}=={f'code_{n:03}.o' for n in range(465)}|{'guest_modules_synth.o'}
(O/'switch-corpus.rsp').write_text('\n'.join(x['object'] for x in rows)+'\n')
save(O/'corpus-receipt.json',dict(task='T2256',status='SWITCH_CORPUS_466_PASS_TARGET_LINKS_PENDING',generator_commit=g['generator_commit'],generation_id=sha(P/'generation.json'),rows=rows,object_count=466,preserved_valid_objects=465,recompiled_objects=1,historical_object_fallback=False,profiler=False,prior_transforms_sha256=sha(P/'transforms.json'),synthetic_note_fix_commit=commit,source_bytes_unchanged=True,unique_ABI2_note_each=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
print('PASS Switch corpus466; preserved465 by source/object/receipt/ABI hashes; synthetic compiled once, body unchanged')
