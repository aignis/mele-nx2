"""T2390 isolated 4.2 objects: sealed T2380 before existing F4 transforms."""
import collections,concurrent.futures,hashlib,json,os,re,shutil,subprocess,sys
from pathlib import Path
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2390-ring-objects';F=R/'out/t2354-f41'
os.environ.update(GIT_DIR=str(R/'.git/worktrees/wt-e1-plan-runtime'),GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W))
sys.path.insert(0,str(W/'scripts/t2357'));from barriers import apply,digest
sys.path.insert(0,str(W/'scripts/t2380'));from compose import body
sys.path.insert(0,str(W/'tools'));from macho_asm_to_elf import convert
from rewrite_flagm2 import rewrite
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sys.path.insert(0,str(W/'scripts'));from cpu_abi import require
sha=lambda p:digest(Path(p).read_bytes())
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2)+'\n')
def one(name):
 d=O/name;d.mkdir(parents=True,exist_ok=True);m=W/'metadata/tasks/T2380'/name
 plan=json.loads((m/'plan.json').read_text());cb=(m/'contract.json').read_bytes()
 source=F/'emitted'/name/(name+'.s');raw=source.read_bytes();image=(R/'out/wt-yield/out/lift/guest_image.bin').read_bytes()
 patched,rec=apply(raw,image,plan,cb)
 assert digest(patched)==next(g['output_sha256'] for g in json.loads((W/'metadata/tasks/T2380/composition.json').read_text())['groups'] if Path(g['source']).stem==name)
 (d/'patched.s').write_bytes(patched);convert(d/'patched.s',d/'elf.s')
 stats=collections.Counter();problems=[];text=rewrite((d/'elf.s').read_text(),name,stats,problems);assert not problems,problems
 (d/'noflagm2.s').write_text(text)
 subprocess.run(['python3',str(W/'scripts/t2273/tag_abi.py'),str(d/'noflagm2.s'),str(d/'final.s')],check=True)
 final=(d/'final.s').read_bytes();baseline=(F/'sources'/(name+'.s')).read_bytes()
 stripped=re.sub(rb'    // T2357 R_[0-9a-f]+ (?:publish|observe)\n    dmb ish\n',b'',final)
 assert stripped==baseline,name
 assert final.count(b'// T2357 R_')==len(plan['sites'])
 if name=='code_174':
  for fence,pc in [(0x8fd714,0x8fd732),(0x8fd812,0x8fd830),(0x8fd896,0x8fd8bc),(0x8fd912,0x8fd930)]:
   assert body(final.decode(),fence)==body(baseline.decode(),fence)
   assert body(final.decode(),pc)==body(baseline.decode(),pc)
   assert 'dmb ish' in body(final.decode(),fence)
 save(d/'delta.json',dict(name=name,sites=len(plan['sites']),roles=collections.Counter(s['role'] for s in plan['sites']),only_delta='sealed 913 DMB additions across candidate; removing annotations+DMB gives byte-identical F4 final source',baseline_sha256=digest(baseline),final_sha256=digest(final),transform_receipt=rec))
def build():
 assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
 O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t2390');B.mkdir(parents=True,exist_ok=True)
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip()
 composition=json.loads((W/'metadata/tasks/T2380/composition.json').read_text());groups=composition['groups'];assert len(groups)==60
 base=json.loads((F/'corpus-receipt.json').read_text());prior={r['name']:r for r in base['rows']}
 def compile_one(g):
  name=Path(g['source']).stem;d=O/name;d.mkdir(exist_ok=True);obj=B/(name+'.o');receipt=d/'compile.json';src=d/'final.s'
  inputs=[dict(local_path=str(R/g['source'])),dict(local_path=str(R/'out/wt-yield/out/lift/guest_image.bin'))]+[dict(local_path=str(W/'metadata/tasks/T2380'/name/p),repo=str(W),commit=commit,git_path='metadata/tasks/T2380/'+name+'/'+p) for p in ['plan.json','contract.json']]
  inputs += [dict(local_path=str(W/p),repo=str(W),commit=commit,git_path=p) for p in ['scripts/t2357/barriers.py','tools/macho_asm_to_elf.py','tools/rewrite_flagm2.py','scripts/t2273/tag_abi.py','scripts/t2256/preserve_note.py','scripts/cpu_abi.py']]
  transform=dict(name='sealed-T2380-and-existing-F4-lowering',script=dict(local_path=str(Path(__file__)),repo=str(W),commit=commit,git_path='scripts/t2390/candidate.py'),inputs=inputs,outputs=[str(src)],command=['python3',str(Path(__file__)),'--one',name])
  cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-c','-mcpu=cortex-a78c+crypto',str(src),'-o',str(obj)]
  rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=cmd,source_repo=str(W),source_commit=commit,generated_sources=[str(src)],transform_specs=[transform]);(d/'compile.log').write_text(out+err);assert rc==0,(name,err[-2000:]);require([obj])
  delta=json.loads((d/'delta.json').read_text());assert delta['baseline_sha256']==prior[name+'.o']['source_sha256']
  dest=d/(name+'.o');shutil.copyfile(obj,dest)
  return dict(name=name+'.o',source=str(src),source_sha256=sha(src),object=str(dest),object_sha256=sha(dest),compile_receipt=str(receipt),compile_receipt_sha256=sha(receipt),replaces=prior[name+'.o'],delta=delta)
 with concurrent.futures.ThreadPoolExecutor(4) as pool:rows=list(pool.map(compile_one,groups))
 assert sum(r['delta']['roles'].get('observe',0) for r in rows)==912
 assert sum(r['delta']['roles'].get('publish',0) for r in rows)==1
 replacements={r['name']:r for r in rows};combined=[]
 for old in base['rows']:
  assert sha(old['object'])==old['object_sha256']
  combined.append(replacements.get(old['name'],old))
 assert len(combined)==466
 save(O/'replacement-recipe.json',dict(task='T2390',commit=commit,base_receipt_sha256=sha(F/'corpus-receipt.json'),status='CANDIDATE_LOCAL_ORDER_ONLY',objects=60,observe=912,publish=1,wraps_unchanged=4,other_source_delta=None,producer_exclusion='UNRESOLVED',rows=rows))
 save(O/'candidate-corpus.json',dict(task='T2390',rows=combined,inherited=406,replaced=60))
 (O/'corpus.rsp').write_text('\n'.join(r['object'] for r in combined)+'\n')
 print('PASS 60 objects, 912 observations, 1 publication, 4 unchanged wraps; 406 inherited objects')
if __name__=='__main__':
 if len(sys.argv)==3 and sys.argv[1]=='--one':one(sys.argv[2])
 else:build()
