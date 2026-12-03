"""Fresh-only 465 numbered chunks plus synthetic source; no object fallback."""
from pathlib import Path
import hashlib,json,subprocess,concurrent.futures,shutil,sys,datetime,os,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2328-af-variant';B=Path('/tmp/me1-build/t2328-switch');C=Path('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc')
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-plan-runtime',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W))
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sys.path.insert(0,str(W/'scripts'));from cpu_abi import require
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,log):
 with log.open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
def main():
 start=datetime.datetime.now(datetime.timezone.utc).isoformat()
 assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
 g=json.loads((O/'generation.json').read_text());assert g['returncode']==0 and g['profiler'] is False
 m=json.loads((R/'out/t2213-f3-corpus/input-manifest.json').read_text());assert len(m['inputs'])==466
 assert all(sha(Path(x['path']))==x['sha256'] for x in m['inputs'])
 assert sha(Path(m['image']['path']))==m['image']['sha256']
 inventory=json.loads((O/'inventory.json').read_text());recovered=[]
 for report in sorted((O/'emitted').glob('code_*/jump-tables.json')):
  recovered += [dict(chunk=report.parent.name,**x) for x in (json.loads(report.read_text()) or [])]
 key=lambda x:(x['chunk'],x['function'],x['site'])
 assert sorted(recovered,key=key)==sorted(inventory['rows'],key=key) and len(recovered)==8300
 gen=sorted((O/'emitted').glob('code_*/*.s'));assert {p.name for p in gen}=={f'code_{n:03}.s' for n in range(465)}
 sources=gen+[R/'out/t2213-f3-corpus/inputs/guest_modules_synth.s'];assert len(sources)==466
 B.mkdir(parents=True,exist_ok=False);E=O/'elf';E.mkdir(exist_ok=False)
 commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD']).decode().strip()
 tools=[W/'tools/macho_asm_to_elf.py',W/'tools/rewrite_flagm2.py',W/'scripts/t2273/tag_abi.py',W/'scripts/cpu_abi.py',Path(__file__)]
 for p in tools:
  blob=subprocess.check_output(['git','-C',str(W),'show',commit+':'+p.relative_to(W).as_posix()])
  if p.read_bytes()!=blob:
   assert p.read_bytes().replace(b'\r\n',b'\n')==blob;p.write_bytes(blob)
  assert p.read_bytes()==blob
 def convert(p):
  q=E/p.name;cmd=['python3',str(tools[0]),str(p),str(q)];before=sha(p);run(cmd,O/(p.stem+'.convert.log'));assert sha(p)==before
  return dict(input=str(p),input_sha256=before,output=str(q),output_sha256=sha(q),command=cmd)
 with concurrent.futures.ThreadPoolExecutor(4) as pool:converted=list(pool.map(convert,sources))
 cmd=['python3',str(tools[1]),str(E),str(O/'noflagm2'),'--entry-stats'];run(cmd,O/'flagm2.log')
 p=E/'guest_modules_synth.s';data=p.read_bytes()
 pat=re.compile(rb'    // PF BEGIN\n    stp x29, x30, \[sp, #-16\]!\n    bl pf_bridge\n    \.word ([0-9]+), 0\n    \.quad ([0-9]+)\n    ldp x29, x30, \[sp\], #16\n    // PF END\n')
 clean,n=pat.subn(b'',data);assert b'pf_bridge' not in clean and b'PF BEGIN' not in clean
 (O/'noflagm2/guest_modules_synth.s').write_bytes(clean)
 save(O/'transforms.json',dict(game_commit=commit,generator_manifest_sha256=sha(O/'generation.json'),generator_sources_sha256=sha(O/'generator-sources.json'),source_inventory_sha256=sha(O/'inventory-resolution.json'),tools={str(p.relative_to(W)):sha(p) for p in tools},conversions=converted,flagm2_command=cmd,synthetic_profiler_hooks_removed=n,profiler=False,outputs=[dict(path=str(p),sha256=sha(p)) for p in sorted((O/'noflagm2').glob('*.s'))]))
 (O/'sources').mkdir(exist_ok=False);(O/'objects').mkdir(exist_ok=False);(O/'compile-receipts').mkdir(exist_ok=False)
 prior={x['name']:x for x in json.loads((R/'out/t2273-jump-metadata/corpus-receipt.json').read_text())['rows']}
 def compile_one(p):
  q=O/'sources'/p.name;obj=B/(p.stem+'.o');receipt=O/'compile-receipts'/(p.stem+'.json');assert not obj.exists()
  command=[str(C),'-c','-mcpu=cortex-a78c+crypto',str(q),'-o',str(obj)]
  transform=dict(name='existing-CPU-ABI-tag',script=dict(local_path=str(tools[2]),repo=str(W),commit=commit,git_path=tools[2].relative_to(W).as_posix()),inputs=[dict(local_path=str(p)),dict(local_path=str(O/'transforms.json')),dict(local_path=str(O/'generation.json')),dict(local_path=str(tools[3]),repo=str(W),commit=commit,git_path='scripts/cpu_abi.py')],outputs=[str(q)],command=['python3',str(tools[2]),str(p),str(q)])
  subprocess.run(transform['command'],check=True)
  prev=prior[obj.name]
  if sha(q)==prev['source_sha256']:
   assert sha(prev['object'])==prev['object_sha256'] and sha(prev['source'])==sha(q)
   assert sha(prev['compile_receipt'])==prev['compile_receipt_sha256']
   return dict(prev,preserved_by_exact_source_and_object_hash=True,equivalent_new_source=str(q),equivalent_new_source_sha256=sha(q))
  rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=command,source_repo=str(W),source_commit=commit,generated_sources=[str(q)],transform_specs=[transform]);(O/(p.stem+'.compile.log')).write_text(out+err);assert rc==0,(p,err[-2500:]);require([obj])
  dest=O/'objects'/obj.name;shutil.copyfile(obj,dest)
  return dict(name=obj.name,source=str(q),source_sha256=sha(q),object=str(dest),object_sha256=sha(dest),compile_receipt=str(receipt),compile_receipt_sha256=sha(receipt),fresh_assembly=True)
 inputs=sorted((O/'noflagm2').glob('*.s'));assert len(inputs)==466
 with concurrent.futures.ThreadPoolExecutor(4) as pool:rows=list(pool.map(compile_one,inputs))
 assert len(rows)==466 and len({r['name'] for r in rows})==466
 (O/'corpus.rsp').write_text('\n'.join(r['object'] for r in rows)+'\n')
 save(O/'corpus-receipt.json',dict(task='T2328',status='FRESH_ASSEMBLY_ONLY_VALIDATION_PENDING',rows=rows,preserved_objects=sum(x.get('preserved_by_exact_source_and_object_hash',False) for x in rows),object_count=len(rows),historical_object_fallback=False,input_manifest_sha256=sha(R/'out/t2213-f3-corpus/input-manifest.json'),generation_manifest_sha256=sha(O/'generation.json'),transforms_manifest_sha256=sha(O/'transforms.json'),utc_start=start,utc_end=datetime.datetime.now(datetime.timezone.utc).isoformat()))
 print('FRESH_ASSEMBLY',len(rows))
if __name__=='__main__':main()
