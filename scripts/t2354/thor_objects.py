"""Compile an independent Thor corpus and regenerate dispatch from the same sources."""
from pathlib import Path
import subprocess,sys,json,hashlib,shutil,concurrent.futures,os,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2354-f41';B=Path('/tmp/me1-build/t2354-thor');B.mkdir(parents=True,exist_ok=False)
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e2-fixed',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W))
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt,_run_transformation
sys.path.insert(0,str(W/'scripts'));from cpu_abi import require
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
m=json.loads((O/'corpus-receipt.json').read_text());assert m['object_count']==466 and not m['historical_object_fallback'];assert all(sha(x['object'])==x['object_sha256'] for x in m['rows'])
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD']).decode().strip()
T=O/'thor';T.mkdir(exist_ok=False)
prior={x['name']:x for x in json.loads((R/'out/t2328-af-variant/thor-corpus-receipt.json').read_text())['rows']}
def compile(p):
 prev=prior[p.stem+'.o']
 if sha(p)==prev['source_sha256']:
  assert sha(prev['source'])==sha(p) and sha(prev['object'])==prev['object_sha256'] and sha(prev['compile_receipt'])==prev['compile_receipt_sha256']
  return dict(prev,preserved_by_exact_source_and_object_hash=True,equivalent_new_source=str(p),equivalent_new_source_sha256=sha(p))
 obj=B/(p.stem+'.o');receipt=T/(p.stem+'.compile.json');cmd=['aarch64-linux-gnu-gcc','-c','-mcpu=cortex-a78c+crypto',str(p),'-o',str(obj)]
 r,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=cmd,generated_sources=[str(p)]);assert rc==0,(p,err[-2500:]);require([obj]);dest=T/obj.name;shutil.copyfile(obj,dest)
 return dict(name=dest.name,source=str(p),source_sha256=sha(p),object=str(dest),object_sha256=sha(dest),compile_receipt=str(receipt),compile_receipt_sha256=sha(receipt),fresh_assembly=True)
with concurrent.futures.ThreadPoolExecutor(4) as pool:rows=list(pool.map(compile,[Path(row['source']) for row in m['rows']]))
assert len(rows)==466
# The existing dispatch generator reads the complete flat newly emitted source set.
tool=W/'tools/gen_dispatch_table.py';blob=subprocess.check_output(['git','-C',str(W),'show',commit+':tools/gen_dispatch_table.py']);assert tool.read_bytes().replace(b'\r\n',b'\n')==blob;tool.write_bytes(blob)
F=B/'dispatch-inputs';F.mkdir();
for row in m['rows']:(F/Path(row['source']).name).symlink_to(row['source'])
(O/'dispatch-inputs.json').write_text(json.dumps({row['name']:dict(source=row['source'],sha256=row['source_sha256']) for row in m['rows']},indent=2)+'\n')
D=O/'dispatch';spec=dict(name='fresh-complete-dispatch',script=dict(local_path=str(tool),repo=str(W),commit=commit,git_path='tools/gen_dispatch_table.py'),inputs=[dict(local_path=x['source']) for x in m['rows']],outputs=[str(D/'dispatch_gen.c'),str(D/'dispatch_gen.h')],command=['python3',str(tool),str(F),str(D)])
rec=_run_transformation(spec,str(W),commit);assert rec['returncode']==0;save(O/'dispatch-generation.json',rec)
# Every generated row must resolve to an actual newly compiled definition.
defs=set()
for row in rows:
 for line in subprocess.check_output(['aarch64-linux-gnu-nm','--defined-only',row['object']],text=True).splitlines():
  p=line.split()
  if len(p)==3 and p[2].startswith('_fn_0x'):defs.add(p[2])
text=(D/'dispatch_gen.c').read_text();old_dispatch=(R/'out/t2273-jump-metadata/dispatch/dispatch_gen.c').read_text();assert text==old_dispatch,'Global dispatch changed';table=set(re.findall(r'^void (_fn_0x[0-9a-f]+)\(void\);',text,re.M));assert table==defs,(len(table),len(defs))
support=[]
header=W/'runtime/bare/guest_context_abi.h';blob=subprocess.check_output(['git','-C',str(W),'show',commit+':runtime/bare/guest_context_abi.h']);assert header.read_bytes().replace(b'\r\n',b'\n')==blob;header.write_bytes(blob)
for target,compiler in [('switch','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'),('thor','aarch64-linux-gnu-gcc')]:
 obj=D/(target+'-dispatch_gen.o');receipt=D/(target+'-dispatch_gen.compile.json');cmd=[compiler,'-O2','-fPIE',*(['-mtp=soft'] if target=='switch' else []),'-include',str(W/'runtime/bare/guest_context_abi.h'),'-c',str(D/'dispatch_gen.c'),'-o',str(obj)]
 r,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=cmd,generated_sources=[str(D/'dispatch_gen.c')],source_repo=str(W),source_commit=commit,headers=[('runtime/bare/guest_context_abi.h',str(W/'runtime/bare/guest_context_abi.h'))]);assert rc==0,err
 support.append(dict(target=target,name='dispatch_gen.o',object=str(obj),object_sha256=sha(obj),compile_receipt=str(receipt),compile_receipt_sha256=sha(receipt)))
save(O/'thor-corpus-receipt.json',dict(task='T2354',status='FRESH_TARGET_OBJECTS_NOT_LINKED',rows=rows,support=support,object_count=466,dispatch_entries=len(defs),shared_switch_sources_manifest_sha256=sha(O/'corpus-receipt.json'),dispatch_generation_sha256=sha(O/'dispatch-generation.json'),historical_object_fallback=False))
print('THOR fresh corpus',len(rows),'dispatch',len(defs))
