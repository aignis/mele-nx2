from pathlib import Path
import subprocess,os,json,datetime,shutil,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201';E=O/'indirect-hit-prologue-evidence-t1862';repo=Path('/home/icasula/e1-spin-fastpath/src')
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1862-publication-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',str(repo),*args],input=input,env=env).decode().strip()
parent='924f685bd1b5cf5711f7fe1c599876d4dd587188';branch='entrega/1862-indirect-hit-prologue';work='e2/t1862-indirect-hit-prologue'
identity={'parent':parent,'repository':str(repo),'local_integration':git('rev-parse','integration/me1'),'remote_integration':git('ls-remote','origin','refs/heads/integration/me1'),'checkout_status':git('status','--porcelain'),'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'df_root':subprocess.check_output(['df','-h','/']).decode()}
(E/'publication-identity.json').write_text(json.dumps(identity,indent=2)+'\n')
git('read-tree',parent)
files=[O/'indirect-hit-prologue-recipe.json',O/'indirect-hit-prologue-research-t1862.py',O/'indirect-hit-prologue-publish-t1862.py']+list(E.glob('*'))
for p in files:
 if p.is_file():
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
tree=git('write-tree');commit=git('commit-tree',tree,'-p',parent,input=b'T1862: research packed indirect-hit register reuse without ABI deadness assumptions\n')
for b in [work,branch]:
 assert not git('ls-remote','origin','refs/heads/'+b),'branch already exists'
 git('update-ref','refs/heads/'+b,commit);git('push','origin','refs/heads/'+b+':refs/heads/'+b)
 remote=git('ls-remote','origin','refs/heads/'+b);assert remote.split()[0]==commit
assert git('rev-parse','integration/me1')==identity['local_integration']
receipt={'branch':branch,'work_branch':work,'commit':commit,'remote':remote,'push_verified':True,'recipe_sha256':hashlib.sha256((O/'indirect-hit-prologue-recipe.json').read_bytes()).hexdigest()}
(O/'indirect-hit-prologue-publication-t1862.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
