from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I06-packed-cache';repo=Path('/home/icasula/e1-spin-fastpath/src')
assert (O/'verification.json').exists()
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1845-I06/publication-t1847-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',str(repo),*args],input=input,env=env).decode().strip()
parent=json.loads((O/'publication.json').read_text())['commit'];branch='entrega/1847-I06-final-gate-cut'
# New delivery based on frozen integration identity.
identity={'repository':str(repo),'local_integration':git('rev-parse','integration/me1'),'composition_parent':parent,'remote_integration':git('ls-remote','origin','refs/heads/integration/me1'),'tree_status':git('status','--porcelain'),'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']}}
(O/'final-gate-evidence-t1846/publication-identity.json').write_text(json.dumps(identity,indent=2))
git('read-tree',parent)
for p in [O/'final-gate-evidence.json',O/'final-gate-cut-t1846.py',O/'loader-cut-t1846.py',O/'loader-intervals-t1846.py',O/'bounded-cut-t1847.py',O/'publish-t1847.py']+list((O/'final-gate-evidence-t1846').glob('*')):
 if p.is_file() and p.name!='startup-callgraph.json':
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
p=R/'out/night-20261201/STATUS.md';obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
tree=git('write-tree');commit=git('commit-tree',tree,'-p',parent,input=b'T1847: bounded final I06 isolation, loader contract and unresolved startup targets\n');git('update-ref','refs/heads/'+branch,commit)
git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==commit
(O/'publication-t1847.json').write_text(json.dumps({'branch':branch,'commit':commit,'remote':remote},indent=2));print(branch,commit,'push verified',remote)
