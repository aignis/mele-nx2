from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I01-dispatch-control';E=O/'isa-evidence-t1797';repo='/home/icasula/e1-spin-fastpath/src'
assert json.loads((O/'isa.json').read_text())['status']=='PASS_ISA_ONLY'
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1789-I01/publication-t1797-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',repo,*args],input=input,env=env).decode().strip()
parent=json.loads((O/'publication.json').read_text())['commit'];branch='entrega/1797-I01-isa';assert not git('branch','--list',branch)
(E/'publication-identity.json').write_text(json.dumps(dict(parent=parent,repository=repo,status=git('status','--porcelain'),remote_parent=git('ls-remote','origin','refs/heads/entrega/1794-I01-dispatch-control'),free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2))
git('read-tree',parent)
for p in [O/'isa.json']+list(E.iterdir()):
 if p.is_file():
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
tree=git('write-tree');commit=git('commit-tree',tree,'-p',parent,input=b'T1797: final I01 ISA audit and ELF/NRO relocation binding\n');git('update-ref','refs/heads/'+branch,commit);git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==commit
(E/'publication.json').write_text(json.dumps(dict(branch=branch,commit=commit,remote=remote),indent=2));print(branch,commit,'push verified',remote)
