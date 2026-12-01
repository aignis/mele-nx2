from pathlib import Path
import subprocess,os,json,datetime
root=Path('/mnt/v/masseffect/me1-sw2'); repo=Path('/home/icasula/e1-spin-fastpath/src')
env=os.environ.copy(); env['GIT_INDEX_FILE']=str(root/'out/139-no-stack-dmb/git-index-t1750')
def git(*args,input=None):
 return subprocess.check_output(['git','-C',str(repo),*args],input=input,env=env).decode().strip()
parent='c9ca7f0da099e687c267799338696d2b4b947c3e'
git('read-tree',parent)
for folder in ['139-no-stack-dmb','140-no-corpus-dmb']:
 od=root/'out'/folder
 paths=[od/n for n in ['startup-dossier.json','isa.json','verification.json']]
 paths += list(od.glob('*t1750.py'))
 for p in paths:
  obj=git('hash-object','-w','--stdin',input=p.read_bytes())
  git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(root)))
tree=git('write-tree'); commit=git('commit-tree',tree,'-p',parent,input=b'T1750: record startup deltas and executable ISA derivation\n')
branch='entrega/1750-startup139-140'
git('update-ref','refs/heads/'+branch,commit)
print('commit',commit,flush=True)
print(git('push','origin','refs/heads/'+branch+':refs/heads/'+branch),flush=True)
print(git('ls-remote','origin','refs/heads/'+branch),flush=True)
(root/'out/139-no-stack-dmb/publication-t1750.json').write_text(json.dumps({'branch':branch,'commit':commit,'remote':git('ls-remote','origin','refs/heads/'+branch)},indent=2))
