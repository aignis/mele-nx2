from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/packed-cache-model';repo=Path('/home/icasula/e1-spin-fastpath/src')
assert (O/'access-inventory.json').exists()
Path('/tmp/me1-build/t1827-I03').mkdir(exist_ok=True,parents=True)
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1827-I03/publication-t1827-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',str(repo),*args],input=input,env=env).decode().strip()
parent='9db3b2d0c24597367066a8bd7bebae54ae3a400b';branch='entrega/1827-packed-access-inventory'
assert not git('branch','--list',branch),'Branch already exists; preserve it'
identity={'repository':str(repo),'local_integration':git('rev-parse','integration/me1'),'composition_parent':parent,'remote_integration':git('ls-remote','origin','refs/heads/integration/me1'),'tree_status':git('status','--porcelain'),'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']}}
(O/'access-publication-identity.json').write_text(json.dumps(identity,indent=2))
git('read-tree',parent)
for p in [x for x in O.iterdir() if x.name.startswith(('access-','inventory-probe-t1827','close-inventory-t1827','publish-t1827'))]:
 if p.is_file():
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
tree=git('write-tree');commit=git('commit-tree',tree,'-p',parent,input=b'T1827: inventory I02 cache access and publication with explicit lifetime gaps\n');git('update-ref','refs/heads/'+branch,commit)
git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==commit
(O/'access-publication.json').write_text(json.dumps({'branch':branch,'commit':commit,'remote':remote},indent=2));print(branch,commit,'push verified',remote)
