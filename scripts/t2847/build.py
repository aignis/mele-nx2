"""Build paired dispatch objects with source/transform receipts, retaining peers by hash."""
from pathlib import Path
import subprocess,sys,json,hashlib,shutil,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2847';B=Path('/home/icasula/me1-build/t2847');B.mkdir(parents=True,exist_ok=True);C=sys.argv[1];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert json.loads((O/'directed.json').read_text())['status']=='PASS'
os.environ.update(GIT_DIR=str(R/'.git/worktrees/wt-e1-plan-runtime'),GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W));sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
src=O/'dispatch_gen.c';original=R/'out/t2354-f41/dispatch/dispatch_gen.c';script=W/'scripts/t2847/transform.py'
# Seal the unchanged domain before compiling any variant.
subprocess.run([sys.executable,script,original,src],check=True)
a=original.read_text().split('const dispatch_row recomp_dispatch_rows[] = {')[1].split('};')[0];b=src.read_text().split('const dispatch_row recomp_dispatch_rows[] = {')[1].split('};')[0];assert a==b
rows=a.count('ull,');assert rows==75320
for platform,cc in [('thor','aarch64-linux-gnu-gcc'),('switch','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc')]:
 if '--switch-only' in sys.argv and platform!='switch':continue
 for mode in ['off','on']:
  flags=['-O2','-fPIE','-DLIFT_INDIRECT_CACHE']+(['-D__SWITCH__'] if platform=='switch' else [])+(['-DLIFT_INDIRECT_ROW_CACHE'] if mode=='on' else [])
  for kind,source in [('bridge',W/'runtime/bare/dispatch_guest.S'),('lookup',src)]:
   name=platform+'-'+mode+'-'+kind;obj=B/(name+'.o');dep=B/(name+'.d');cmd=[cc,*flags,'-I'+str(W/'runtime/bare'),'-c',str(source),'-o',str(obj),'-MMD','-MF',str(dep)];spec=[]
   if kind=='lookup':spec=[dict(name='immutable-row adapter',script=dict(local_path=str(script),repo=str(R),commit=C,git_path='scripts/t2847/transform.py'),inputs=[dict(local_path=str(original)),dict(local_path=str(W/'tools/gen_dispatch_table.py'))],outputs=[str(src)],command=[sys.executable,str(script),str(original),str(src)])]
   rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(O/(name+'.receipt.json')),command=cmd,source_repo=str(R),source_commit=C,depfile=str(dep),depfile_repo_root=str(W),generated_sources=[str(src)] if kind=='lookup' else [],transform_specs=spec);(O/(name+'.log')).write_text(out+err);assert rc==0,(name,err);shutil.copyfile(obj,O/obj.name);print(name,'PASS',flush=True)
(O/'build.json').write_text(json.dumps(dict(commit=C,rows=rows,table_source_unchanged=True,original_sha256=sha(original),status='PASS_NEW_OBJECTS_INHERITED_PEERS_BY_HASH'),indent=2))
