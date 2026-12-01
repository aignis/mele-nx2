from pathlib import Path
import subprocess,os,json,datetime
root=Path('/mnt/v/masseffect/me1-sw2'); repo=Path('/home/icasula/e1-spin-fastpath/src')
env=os.environ.copy(); env['GIT_INDEX_FILE']=str(root/'out/139-no-stack-dmb/git-index-t1733')
def git(*args,input=None):
 return subprocess.check_output(['git','-C',str(repo),*args],input=input,env=env).decode().strip()
parent='76b7cb8930d2857bee9ca6190154a7f90769cc22'
git('read-tree',parent)
for folder in ['139-no-stack-dmb','140-no-corpus-dmb']:
 od=root/'out'/folder
 paths=[od/n for n in ['compose_variant.py','verification.json','load-order-comparison.json','check_nro.log','compose-t1733.log','link-inputs/corpus.rsp','link-inputs/link-command.json','link-inputs/preserved-archives.json']]
 paths += list(od.glob('*t1733.py'))
 for p in paths:
  obj=git('hash-object','-w','--stdin',input=p.read_bytes())
  git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(root)))
tree=git('write-tree'); commit=git('commit-tree',tree,'-p',parent,input=b'T1733: compose isolated diagnostic barriers 139 and 140 on exact 133\n')
branch='entrega/1733-barriers139-140'
git('update-ref','refs/heads/'+branch,commit)
print('commit',commit,flush=True)
print(git('push','origin','refs/heads/'+branch+':refs/heads/'+branch),flush=True)
print(git('ls-remote','origin','refs/heads/'+branch),flush=True)
(root/'out/139-no-stack-dmb/publication-t1733.json').write_text(json.dumps({'branch':branch,'commit':commit,'remote':git('ls-remote','origin','refs/heads/'+branch)},indent=2))
