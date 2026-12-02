from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I06-packed-cache';repo=Path('/home/icasula/e1-spin-fastpath/src')
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1851-publication-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',str(repo),*args],input=input,env=env).decode().strip()
parent=json.loads((O/'publication-t1847.json').read_text())['commit'];branch='entrega/1851-I06-preconstructor-publication'
identity={'parent':parent,'repository':str(repo),'local_integration':git('rev-parse','integration/me1'),'remote_integration':git('ls-remote','origin','refs/heads/integration/me1'),'checkout_status':git('status','--porcelain'),'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'df_root':subprocess.check_output(['df','-h','/']).decode()}
(O/'preconstructor-t1851/publication-identity.json').write_text(json.dumps(identity,indent=2))
git('read-tree',parent)
files=[O/n for n in ['preconstructor-publication.json','preconstructor-t1851.py','publication-proof-t1851.py','finalize-publication-t1851.py','publish-t1851.py']]+list((O/'preconstructor-t1851').glob('*'))
for p in files:
 if p.is_file():
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
tree=git('write-tree');commit=git('commit-tree',tree,'-p',parent,input=b'T1851: prove preconstructor publication of new I06 packed dependencies within inherited loader contract\n');git('update-ref','refs/heads/'+branch,commit)
git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==commit
(O/'publication-t1851.json').write_text(json.dumps({'branch':branch,'commit':commit,'remote':remote},indent=2));print(branch,commit,'push verified',remote)
