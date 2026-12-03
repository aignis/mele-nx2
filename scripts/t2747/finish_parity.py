"""Persist evaluated T2737 evidence on its own branch without checking out its ancestry."""
from pathlib import Path
import subprocess,json,os,hashlib
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2737')
call=lambda args,**kw:subprocess.check_output(['git',*args],cwd=W,**kw)
branch='e1/t2737-pfaf-port';old=call(['rev-parse',branch]).decode().strip();e=json.loads((O/'evaluation.json').read_text());assert e['status']=='COMPLETE_8_PAIRS'
x=json.loads(call(['show',old+':metadata/tasks/T2737/receipt.json']));assert x['task']=='T2737';x.update(status='COMPLETE_8_PAIRS',evaluation_sha256=hashlib.sha256((O/'evaluation.json').read_bytes()).hexdigest(),summary=e['metrics'])
blob=call(['hash-object','-w','--stdin'],input=(json.dumps(x,indent=2)+'\n').encode()).decode().strip();env=dict(os.environ,GIT_INDEX_FILE=str(O/'finalize.index'))
call(['read-tree',old],env=env);call(['update-index','--add','--cacheinfo','100644,'+blob+',metadata/tasks/T2737/receipt.json'],env=env);tree=call(['write-tree'],env=env).decode().strip();new=call(['commit-tree',tree,'-p',old],input=b'T2737 preserve completed eight-pair parity evaluation\n').decode().strip();call(['update-ref','refs/heads/'+branch,new,old]);subprocess.run(['git','push','origin',new+':refs/heads/'+branch,new+':refs/heads/entrega/2737-pfaf-port'],cwd=W,check=True)
remote=call(['ls-remote','origin','refs/heads/'+branch,'refs/heads/entrega/2737-pfaf-port']).decode();assert len(remote.splitlines())==2 and all(l.split()[0]==new for l in remote.splitlines());(O/'final-remote.json').write_text(json.dumps(dict(commit=new,remote=remote),indent=2));print('T2737_FINAL_PUSH_VERIFIED',new,flush=True)
