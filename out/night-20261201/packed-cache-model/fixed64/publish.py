from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/packed-cache-model/fixed64';repo=Path('/home/icasula/e1-spin-fastpath/src')
assert (O/'verification.json').exists()
Path('/tmp/me1-build/t1823-I03').mkdir(exist_ok=True,parents=True)
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1823-I03/publication-t1823-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',str(repo),*args],input=input,env=env).decode().strip()
parent='aefd17e2fe097e524e1e6866b42a297b613a3320';branch='entrega/1823-packed-cache-fixed64'
assert not git('branch','--list',branch),'Branch already exists; preserve it'
identity={'repository':str(repo),'local_integration':git('rev-parse','integration/me1'),'composition_parent':parent,'remote_integration':git('ls-remote','origin','refs/heads/integration/me1'),'tree_status':git('status','--porcelain'),'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']}}
(O/'publication-identity.json').write_text(json.dumps(identity,indent=2))
git('read-tree',parent)
for p in list(O.iterdir()):
 if p.is_file():
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
tree=git('write-tree');commit=git('commit-tree',tree,'-p',parent,input=b'T1823: record packed-cache model gate blocker and I02 bounds\n');git('update-ref','refs/heads/'+branch,commit)
git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==commit
(O/'publication.json').write_text(json.dumps({'branch':branch,'commit':commit,'remote':remote},indent=2));print(branch,commit,'push verified',remote)
