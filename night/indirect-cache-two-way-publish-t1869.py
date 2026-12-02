from pathlib import Path
import subprocess,os,json,datetime,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201';repo='/home/icasula/e1-spin-fastpath/src'
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1869-publication-index'
def git(*args,data=None):return subprocess.check_output(['git','-C',repo,*args],input=data,env=env).decode().strip()
parent='6b6ce67b0928b12124b153ed352335152635bdd3'
branches=['e2/t1869-indirect-two-way','entrega/1869-indirect-two-way']
for b in branches:
 assert not git('ls-remote','origin','refs/heads/'+b),'remote branch already exists'
 p=subprocess.run(['git','-C',repo,'show-ref','--verify','--quiet','refs/heads/'+b],env=env)
 assert p.returncode==1,'local branch already exists'
# No checkout or real index mutation: publish research using isolated index.
identity={'task':'T1869','parent':parent,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'head':git('rev-parse','HEAD'),'integration_local':git('rev-parse','integration/me1'),'integration_remote':git('ls-remote','origin','refs/heads/integration/me1'),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'df_root':subprocess.check_output(['df','-h','/']).decode(),'scope':'Isolated index publication only, no checkout or integration changes'}
(O/'indirect-cache-two-way-identity-t1869.json').write_text(json.dumps(identity,indent=2)+'\n')
git('read-tree',parent)
files=['indirect-cache-two-way-recipe.json','indirect-cache-two-way-research-t1869.py','indirect-cache-two-way-publish-t1869.py','indirect-cache-two-way-identity-t1869.json']
for f in files:
 p=O/f;obj=git('hash-object','-w','--stdin',data=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
tree=git('write-tree');commit=git('commit-tree',tree,'-p',parent,data=b'T1869: bounded two-way packed indirect cache model on I07\n')
remotes={}
for b in branches:
 git('update-ref','refs/heads/'+b,commit,'0'*40)
 git('push','origin','refs/heads/'+b+':refs/heads/'+b)
 remote=git('ls-remote','origin','refs/heads/'+b);assert remote.split()[0]==commit
 remotes[b]=remote
assert git('rev-parse','HEAD')==identity['head']
assert git('rev-parse','integration/me1')==identity['integration_local']
receipt={'task':'T1869','commit':commit,'remotes':remotes,'push_verified':True,'recipe_sha256':hashlib.sha256((O/files[0]).read_bytes()).hexdigest()}
(O/'indirect-cache-two-way-publication-t1869.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
