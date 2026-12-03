"""One delta from T2406: exclude initialization flag clear; retain every real release."""
from pathlib import Path
import sys,os,json,subprocess,hashlib,copy,shutil,re,collections,importlib.util
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2434';OLD=R/'out/t2406'
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-plan-runtime',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W));sys.path[:0]=[str(W/'scripts/t2406'),str(W/'scripts/t1987')]
from transform import transform
from compile_with_receipt import compile_with_receipt
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp'])>40*1024**3
 O.mkdir(exist_ok=True)
 for n in ['sources','objects','receipts']:(O/n).mkdir(exist_ok=True)
 commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip();old=json.loads((OLD/'manifest.json').read_text());m=copy.deepcopy(old);changed=[];sites=[];retained=[]
 for row in m['rows']:
  for k in ['source','object','compile_receipt']:assert sha(row[k])==row[k+'_sha256']
  raw=Path(row['original_source']).read_text();assert sha(row['original_source'])==row['original_sha256'];new,found=transform(raw)
  assert re.sub(r'    // T2406 observer begin\n.*?    // T2406 observer end\n','',new,flags=re.S)==raw
  dest=O/'sources'/row['name'].replace('.o','.s');dest.write_text(new)
  sites.extend(dict(chunk=row['name'],**r) for r in found)
  if new==Path(row['source']).read_text():retained.append(dict(name=row['name'],source=row['source'],source_sha256=row['source_sha256'],object=row['object'],object_sha256=row['object_sha256'],compile_receipt=row['compile_receipt'],compile_receipt_sha256=row['compile_receipt_sha256']));continue
  previous=copy.deepcopy(row);assert row['name']=='code_174.o'
  assert [r for r in row['sites'] if r not in found]==[dict(pc='0x8f6ad8',event=3,value_register='xzr')]
  assert [r for r in found if r not in row['sites']]==[]
  row.update(source=str(dest),source_sha256=sha(dest),sites=found)
  obj=O/'objects'/row['name'];receipt=O/'receipts'/(row['name']+'.json');cmd=['aarch64-linux-gnu-gcc','-c','-march=armv8.4-a',str(dest),'-o',str(obj)]
  spec=dict(name='T2434-init-exclusion',script=dict(local_path=str(W/'scripts/t2406/transform.py'),repo=str(W),commit=commit,git_path='scripts/t2406/transform.py'),inputs=[dict(local_path=row['original_source'])],outputs=[str(dest)],command=['python3',str(W/'scripts/t2406/transform.py'),row['original_source'],str(dest)])
  rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=cmd,source_repo=str(W),source_commit=commit,generated_sources=[str(dest)],transform_specs=[spec]);assert rc==0,err
  row.update(object=str(obj),object_sha256=sha(obj),compile_receipt=str(receipt),compile_receipt_sha256=sha(receipt),command=cmd)
  changed.append(dict(previous=previous,current=copy.deepcopy(row)))
 assert len(changed)==1 and len(retained)==59
 counts=collections.Counter(r['event'] for r in sites);assert dict(counts)=={1:456,2:680,3:678,4:1,5:5},counts
 assert [r for r in json.loads((OLD/'sites.json').read_text()) if r not in sites]==[dict(chunk='code_174.o',pc='0x8f6ad8',event=3,value_register='xzr')]
 (O/'sites.json').write_text(json.dumps(sites,indent=2))
 c=W/'scripts/t2406/witness.c';obj=O/'objects/witness.o';receipt=O/'receipts/witness.json';cmd=['aarch64-linux-gnu-gcc','-O2','-mno-outline-atomics','-march=armv8.4-a','-c',str(c),'-o',str(obj)]
 rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=cmd,source_repo=str(W),source_commit=commit,sources=[('scripts/t2406/witness.c',str(c))]);assert rc==0,err
 assert sha(c)==old['witness']['sha256'] and sha(obj)==old['witness']['object_sha256']
 replacements={changed[0]['previous']['object']:changed[0]['current']['object'],old['witness']['object']:str(obj)}
 link=[replacements.get(t,t) for t in old['link_command']];elf=O/'thor-ring-stress.elf';link[link.index('-o')+1]=str(elf);link=[('-Wl,-Map='+str(O/'thor-ring-stress.map')) if t.startswith('-Wl,-Map') else t for t in link]
 for r in old['retained_inputs']:assert sha(r['path'])==r['sha256']
 assert sha(old['baseline_elf']['path'])==old['baseline_elf']['sha256']
 p=subprocess.run(link,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
 m.update(task='T2434',status='INITIALIZATION_EXCLUDED_NOT_RUN',source_commit=commit,parent_manifest_sha256=sha(OLD/'manifest.json'),binary=dict(path=str(elf),sha256=sha(elf),bytes=elf.stat().st_size),link_command=link,counts=dict(counts),changed=changed,retained_hook_objects=retained,witness=dict(source=str(c),sha256=sha(c),object=str(obj),object_sha256=sha(obj),command=cmd,compile_receipt=str(receipt),compile_receipt_sha256=sha(receipt)))
 (O/'manifest.json').write_text(json.dumps(m,indent=2));print('PASS only code_174 changed, 59 hook objects retained, witness identical; 1820 sites',flush=True)
 import test;test.O=O;test.B=Path('/tmp/me1-build/t2434');test.B.mkdir(parents=True,exist_ok=True);test.main()
 import finalize;finalize.O=O;finalize.main()
 # Normalize measurement symbols from this exact ELF.
 syms={v.split()[-1]:int(v.split()[0],16) for v in subprocess.check_output(['aarch64-linux-gnu-nm',str(elf)],text=True).splitlines() if len(v.split())==3}
 selected={n:syms[n] for n in ['g_threads','vo_flips']};selected.update({'ring_'+n:syms[n] for n in ['calls','enabled','owner']});(O/'symbols.json').write_text(json.dumps(selected,indent=2))
 print('PASS_T2434_BUILD_QEMU_PROBES')
if __name__=='__main__':main()
