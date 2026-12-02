from pathlib import Path
import os,subprocess,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/semaphore-condvar-bank';repo='/home/icasula/e1-spin-fastpath/src';env=os.environ.copy();env['GIT_INDEX_FILE']='/mnt/v/masseffect/build/t1876-publication-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',repo,*args],input=input,env=env).decode().strip()
parent='bdb2c3a34f0816fde40175f104df8deb830197f8';branches=['e2/t1876-semaphore-bank','entrega/1876-semaphore-bank'];identity={'parent':parent,'checkout_commit':git('rev-parse','HEAD'),'checkout_status':git('status','--porcelain'),'integration_ref':git('rev-parse','integration/me1'),'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']}}
(O/'publication-identity.json').write_text(json.dumps(identity,indent=2));git('read-tree',parent)
for p in O.iterdir():
 if p.is_file() and p.suffix in ['.py','.c','.h','.inc','.json','.log'] and p.name!='publication.json':
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
tree=git('write-tree');commit=git('commit-tree',tree,'-p',parent,input=b'T1876: compare global versus stable per-semaphore conditions with native sanitizer bank and mutants\n')
for branch in branches:git('update-ref','refs/heads/'+branch,commit);git('push','origin','refs/heads/'+branch+':refs/heads/'+branch)
remote=git('ls-remote','origin',*[f'refs/heads/{b}' for b in branches]);assert len(remote.splitlines())==2 and all(l.split()[0]==commit for l in remote.splitlines());(O/'publication.json').write_text(json.dumps({'branches':branches,'commit':commit,'remote':remote,'push_verified':True},indent=2));print(commit,remote)
