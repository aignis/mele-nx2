from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/semaphore-condvar-contract';repo='/home/icasula/e1-spin-fastpath/src'
assert (O/'instruction-binding.json').exists(),'instruction binding must finish before publication'
env=os.environ.copy();env['GIT_INDEX_FILE']='/mnt/v/masseffect/build/t1875-publication-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',repo,*args],input=input,env=env).decode().strip()
parent='e5090fe5e6ff5d0dcf1d058db5dffb4d66396fd3';branches=['e2/t1875-semaphore-contract','entrega/1875-semaphore-contract']
identity={'repository':repo,'parent':parent,'checkout_commit':git('rev-parse','HEAD'),'checkout_status':git('status','--porcelain'),'integration_ref':git('rev-parse','integration/me1'),'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'df_root':subprocess.check_output(['df','-h','/']).decode()}
(O/'publication-identity.json').write_text(json.dumps(identity,indent=2));git('read-tree',parent)
selected=['bind.py','binding.json','instruction-binding.py','instruction-binding.json','model.py','model-results.json','upstream.json','publication-identity.json','publish.py','map-excerpts.txt','lift_threads.c','lift_sync.h','lift_sync.c','me1_sema_signal_n.final.dis','me1_sema_delete.final.dis','me1_sema_cancel.final.dis','sema_wait_core.final.dis']
files=[O.parent/'semaphore-condvar-contract.json']+[O/s for s in selected]
# Hash-pinned upstream sources remain external evidence on disk, URLs in canonical JSON.
for p in files:
 obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
tree=git('write-tree');commit=git('commit-tree',tree,'-p',parent,input=b'T1875: audit I06 effective semaphore synchronization and propose per-object contract\n')
for branch in branches:
 git('update-ref','refs/heads/'+branch,commit);git('push','origin','refs/heads/'+branch+':refs/heads/'+branch)
remote=git('ls-remote','origin',*[f'refs/heads/{b}' for b in branches]);assert len(remote.splitlines())==2 and all(l.split()[0]==commit for l in remote.splitlines())
(O/'publication.json').write_text(json.dumps({'branches':branches,'commit':commit,'remote':remote,'push_verified':True},indent=2));print(commit,remote)
