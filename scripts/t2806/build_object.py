"""Compile one bridge object from immutable blobs, with source/header receipt."""
from pathlib import Path
import subprocess,sys,json,tarfile,io,os,shutil,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2806';T=Path('/tmp/me1-build/t2806');T.mkdir(exist_ok=True,parents=True)
os.environ.update(GIT_DIR=str(R/'.git/worktrees/wt-e1-plan-runtime'),GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W))
mode,platform,commit=sys.argv[1:4];assert mode in ['baseline','candidate'] and platform in ['native','switch'];tag=mode+'-'+platform
S=T/(tag+'-source');S.mkdir(exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'archive',commit,'runtime']))) as f:f.extractall(S,filter='data')
prior=R/('out/t2030-fast-path/linux-objects/sw_trampoline.receipt.json' if platform=='native' else 'out/t2309-f3/sw_trampoline.o.receipt.json');rec=json.loads(prior.read_text());cmd=rec['command'].copy();source=S/'runtime/switch/source/sw_trampoline.S';obj=T/(tag+'.o');dep=T/(tag+'.d')
# Only bridge-local headers are used; all are supplied by this immutable snapshot.
incs=['-I'+str(S/'runtime/bare'),'-I'+str(S/'runtime/switch/source')]
new=[];skip=False
for a in cmd:
 if skip:skip=False;continue
 if a=='-I':skip=True;continue
 if a.startswith('-I'):continue
 new.append(a)
cmd=new;cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(obj)
if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(dep)
else:cmd+=['-MMD','-MF',str(dep)]
cmd+=incs
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
receipt=O/(tag+'.receipt.json');result,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=cmd,sources=[('runtime/switch/source/sw_trampoline.S',str(source))],depfile=str(dep),depfile_repo_root=str(S),source_repo=str(R),source_commit=commit)
(O/(tag+'-build.log')).write_text(out+err);assert rc==0,err
shutil.copyfile(obj,O/(tag+'.o'));print('COMPILED',tag,hashlib.sha256(obj.read_bytes()).hexdigest())
