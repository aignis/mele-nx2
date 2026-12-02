from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/N02-indirect-counter';repo=Path('/home/icasula/e1-spin-fastpath/src')
assert (O/'verification.json').exists()
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1763-N02/publication-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',str(repo),*args],input=input,env=env).decode().strip()
parent=json.loads((O/'preflight.json').read_text())['integration_reference']['commit'];branch='entrega/1763-N02-indirect-counter'
assert not git('branch','--list',branch),'Branch already exists; preserve it'
identity={'repository':str(repo),'local_integration':git('rev-parse','integration/me1'),'composition_parent':parent,'remote_integration':git('ls-remote','origin','refs/heads/integration/me1'),'tree_status':git('status','--porcelain'),'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']}}
(O/'repository-identity.json').write_text(json.dumps(identity,indent=2))
git('read-tree',parent)
for p in O.rglob('*'):
 if p.is_file() and p.suffix in ['.py','.json','.log','.txt']:
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
tree=git('write-tree');commit=git('commit-tree',tree,'-p',parent,input=b'T1763: compose N02 on exact N01 with conditional indirect counter only\n');git('update-ref','refs/heads/'+branch,commit)
git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==commit
(O/'publication.json').write_text(json.dumps({'branch':branch,'commit':commit,'remote':remote},indent=2));print(branch,commit,'push verified',remote)
