"""Compile corrected shim only after T2806 closes; retain all accepted peer objects."""
from pathlib import Path
import subprocess,sys,json,hashlib,shutil,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2814';B=Path('/tmp/me1-build/t2814');B.mkdir(exist_ok=True,parents=True)
assert json.loads((R/'out/t2806/evaluation.json').read_text())['status']=='COMPLETE_8_PAIRS'
C=sys.argv[1];G=['git','--git-dir='+str(R/'.git')];transform=O/'transform.py';transform.write_bytes(subprocess.check_output([*G,'show',C+':scripts/t2816/transform.py']))
old=R/'out/t2693-runtime/sw_libc_shims.c';prior=json.loads((R/'out/t2693-runtime/sw_libc_shims.receipt.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(old)==prior['sources'][0]['sha256_after']
for h in prior['headers']:assert sha(Path(h['local_path']))==h['sha256_after']
src=O/'corrected-shim.c';cmd=prior['command'].copy();obj=B/'corrected-shim.o';dep=B/'corrected-shim.d';cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
os.environ.update(GIT_DIR=str(R/'.git/worktrees/wt-e1-plan-runtime'),GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W));sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
spec=dict(name='T2811 exact three math route substitutions',script=dict(local_path=str(transform),repo=str(R),commit=C,git_path='scripts/t2816/transform.py'),inputs=[dict(local_path=str(old)),dict(local_path=str(R/'out/t2693-runtime/sw_libc_shims.receipt.json'))],outputs=[str(src)],command=[sys.executable,str(transform),'libc',str(old),str(src)])
rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(O/'corrected-shim.receipt.json'),command=cmd,generated_sources=[str(src)],source_repo=str(R),source_commit='f68da6bc',depfile=str(dep),depfile_repo_root=str(R/'out/t2592-thor-01/source'),transform_specs=[spec]);(O/'compile.log').write_text(out+err);assert rc==0,err;shutil.copyfile(obj,O/'corrected-shim.o');assert src.read_bytes().replace(b'\r\n',b'\n')==(R/'out/t2812/corrected-shim.c').read_bytes().replace(b'\r\n',b'\n');print('COMPILED_EXACT_PREPARED_SHIM',sha(obj))
