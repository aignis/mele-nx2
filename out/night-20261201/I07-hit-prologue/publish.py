from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I07-hit-prologue';repo=Path('/home/icasula/e1-spin-fastpath/src')
assert (O/'verification.json').exists()
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1866-I07/publication-t1845-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',str(repo),*args],input=input,env=env).decode().strip()
parent=json.loads((O/'preflight.json').read_text())['integration_reference']['local_commit'];branch='entrega/1866-I07-hit-prologue'
# New delivery based on frozen integration identity.
identity={'repository':str(repo),'local_integration':git('rev-parse','integration/me1'),'composition_parent':parent,'remote_integration':git('ls-remote','origin','refs/heads/integration/me1'),'tree_status':git('status','--porcelain'),'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']}}
(O/'publication-identity.json').write_text(json.dumps(identity,indent=2))
git('read-tree',parent)
for p in O.rglob('*'):
 if p.is_file() and p.suffix in ['.py','.json','.log','.txt','.dis'] and (p.parent != O or p.name not in ['isa.json','review-final.txt','startup-review.txt']) and 'isa-evidence-t1787' not in str(p):
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
tree=git('write-tree');commit=git('commit-tree',tree,'-p',parent,input=b'T1866: compose I07 from exact I06 with sole hit prologue object; PARTIAL_DIAGNOSTIC\n');git('update-ref','refs/heads/'+branch,commit)
git('update-ref','refs/heads/e2/t1866-I07-hit-prologue',commit);git('push','origin','refs/heads/e2/t1866-I07-hit-prologue:refs/heads/e2/t1866-I07-hit-prologue');git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==commit;assert git('ls-remote','origin','refs/heads/e2/t1866-I07-hit-prologue').split()[0]==commit
(O/'publication.json').write_text(json.dumps({'branch':branch,'commit':commit,'remote':remote},indent=2));print(branch,commit,'push verified',remote)
