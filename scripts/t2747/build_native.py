"""Compile baseline and ID candidate with frozen historical native headers; no device access."""
from pathlib import Path
import subprocess,json,sys,tarfile,io,hashlib,shutil,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2747';B=Path('/tmp/me1-build/t2747-native');B.mkdir(parents=True,exist_ok=True)
os.environ.update(GIT_DIR=str(R/'.git/worktrees/wt-e1-plan-runtime'),GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W))
G=['git','--git-dir='+str(R/'.git')];git=lambda *a:subprocess.check_output([*G,*a]);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
head=git('rev-parse','e1/t2747-semaphore-id').decode().strip();ext=Path('/home/icasula/e2-t1178-hle-thor');ec='85863e1bd1375afa54ca66e64abb27a3fde8eb53'
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/'])>40*1024**3
S=O/'native-source';E=O/'native-external';S.mkdir(exist_ok=True);E.mkdir(exist_ok=True)
for target,repo,c,paths in [(S,R,'67a98c2b',['runtime','scripts/t2039']),(E,ext,ec,['runtime/switch/source'])]:
 data=subprocess.check_output(['git','-C',str(repo),'archive',c,*paths])
 with tarfile.open(fileobj=io.BytesIO(data)) as tf:tf.extractall(target,filter='data')
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
rec0=json.loads((R/'out/t2039-thor-f1/lift_threads.receipt.json').read_text());rows=[]
for mode in ['baseline','candidate']:
 src=O/(mode+'.c');gen=['python3',str(W/'scripts/t2747/native.py'),mode,head];subprocess.run(gen,check=True)
 cmd=rec0['command'];cmd=[x.replace('/tmp/me1-build/t2039/source',str(S)).replace(str(ext/'runtime/switch/source'),str(E/'runtime/switch/source')) for x in cmd]
 cmd[cmd.index('-c')+1]=str(src);obj=B/(mode+'.o');dep=B/(mode+'.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/(mode+'.deps'));subprocess.run(probe,capture_output=True,check=True)
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();inputs=[]
 for p in deps:
  q=Path(p)
  for root,repo,c in [(S,R,'67a98c2b'),(E,ext,ec)]:
   if q.is_relative_to(root):
    rel=q.relative_to(root).as_posix();blob=subprocess.check_output(['git','-C',str(repo),'show',c+':'+rel]);assert blob==q.read_bytes(),p
    inputs.append(dict(local_path=p,repo=str(repo),commit=c,git_path=rel))
 inputs+=[dict(local_path=str(S/'scripts/t2039/lift_threads.c'),repo=str(R),commit='67a98c2b',git_path='scripts/t2039/lift_threads.c'),dict(local_path=str(W/'runtime/switch/source/lift_threads.c'),repo=str(W),commit=head,git_path='runtime/switch/source/lift_threads.c')]
 # CRLF checkout normalized snapshot for the transformation input is represented by committed runtime blob.
 runtime=O/'runtime-committed.c';runtime.write_bytes(git('show',head+':runtime/switch/source/lift_threads.c'));inputs[-1]['local_path']=str(runtime)
 transform=dict(name='Exact-T2472-sema-only-on-retained-native-source',script=dict(local_path=str(W/'scripts/t2747/native.py'),repo=str(W),commit=head,git_path='scripts/t2747/native.py'),inputs=inputs,outputs=[str(src)],command=gen)
 receipt=O/(mode+'.native.receipt.json');rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=cmd,generated_sources=[str(src)],transform_specs=[transform],depfile=str(dep))
 (O/(mode+'.native.log')).write_text(out+err);assert rc==0,err
 dest=O/(mode+'-lift_threads.o');shutil.copyfile(obj,dest);rows.append(dict(mode=mode,source_sha256=sha(src),object=str(dest),sha256=sha(dest),receipt_sha256=sha(receipt),header_inputs=len(inputs)-2,command=cmd))
 print('COMPILED_NATIVE',mode,flush=True)
(O/'native-objects.json').write_text(json.dumps(dict(task='T2747',source_commit=head,rows=rows,limits=['Retained historical native object has incomplete historical header provenance; fresh OFF and ON freeze exact same 67a/85863 source headers','Only native object replacement; no whole-runtime rebuild']),indent=2))
