"""Bind retained diagnostic bridge bytes to committed generator with compile receipt."""
from pathlib import Path
import subprocess,sys,json,hashlib,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2825';B=Path('/tmp/me1-build/t2825-receipt');B.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
mode=sys.argv[1] if len(sys.argv)>1 else 'native'
C=json.loads((O/'build.json').read_text())['commit'];prior=json.loads((O/(mode+'-pilot.receipt.json')).read_text());cmd=prior['command'];cmd[cmd.index('-o')+1]=str(B/'bridge.o');cmd[cmd.index('-MF')+1]=str(B/'bridge.d')
os.environ.update(GIT_DIR=str(R/'.git/worktrees/wt-e1-plan-runtime'),GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W))
src=O/'bridge.S';base=R/'out/t2806/baseline-sw_trampoline.S';script=W/'scripts/t2825/transform.py'
spec=dict(name='T2825 exclusive certified threadid bridge',script=dict(local_path=str(script),repo=str(R),commit=C,git_path='scripts/t2825/transform.py'),inputs=[dict(local_path=str(base))],outputs=[str(src)],command=[sys.executable,str(script),str(base),str(src)])
rec,rc,out,err=compile_with_receipt(object_path=str(B/'bridge.o'),receipt_path=str(O/('bridge-generated.receipt.json' if mode=='native' else 'switch-generated.receipt.json')),command=cmd,generated_sources=[str(src)],source_repo=str(R),source_commit=C,depfile=str(B/'bridge.d'),depfile_repo_root=str(W),transform_specs=[spec]);(O/'bridge-receipt-build.log').write_text(out+err);assert rc==0,err
assert sha(B/'bridge.o')==sha(O/(mode+'-pilot.o'))==prior['object']['sha256']
(O/('bridge-generated-identity.json' if mode=='native' else 'switch-generated-identity.json')).write_text(json.dumps(dict(status='EXACT_OBJECT_IDENTITY',linked_object_sha256=sha(O/(mode+'-pilot.o')),generator_commit=C,receipt_sha256=sha(O/('bridge-generated.receipt.json' if mode=='native' else 'switch-generated.receipt.json'))),indent=2));print('PASS_GENERATED_RECEIPT_EXACT_LINKED_OBJECT')
