"""Recompile only overlay after extracting exact committed source/header bytes."""
from pathlib import Path
import subprocess,os,json,hashlib,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2533-fixed720';B=Path('/tmp/me1-build/t2533');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
os.environ.update(GIT_DIR=str(R/'.git/worktrees/t2432-collector'),GIT_WORK_TREE=str(W))
c=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();r=json.loads((R/'out/t2520-fixed720/lift_overlay.o.receipt.json').read_text())
for x in r['sources']+r['headers']:
 if x.get('origin')=='git':
  b=subprocess.check_output(['git','show',c+':'+x['git_path']]);assert hashlib.sha256(b).hexdigest()==x['git_blob_sha256'];(W/x['git_path']).write_bytes(b)
old=r['sources'][0]['repo'];cmd=[x.replace(old,str(W)) for x in r['command']];cmd[cmd.index('-MF')+1]=str(B/'lift_overlay.d');cmd[cmd.index('-o')+1]=str(B/'lift_overlay.o')
wrap=['python3',str(W/'scripts/t1987/compile_with_receipt.py'),'--source-repo',str(W),'--source-commit',c,'--source','runtime/switch/source/lift_overlay.c='+str(W/'runtime/switch/source/lift_overlay.c'),'--object',str(B/'lift_overlay.o'),'--output-receipt',str(O/'lift_overlay.o.receipt.json'),'--depfile',str(B/'lift_overlay.d'),'--depfile-repo-root',str(W),'--']+cmd
subprocess.run(wrap,check=True,cwd=B);shutil.copyfile(B/'lift_overlay.o',O/'lift_overlay.o')
print('NEW_OBJECT',hashlib.sha256((O/'lift_overlay.o').read_bytes()).hexdigest())
