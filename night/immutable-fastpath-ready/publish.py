from pathlib import Path
import subprocess,os,json,hashlib,shutil,datetime
R=Path('/mnt/v/masseffect/me1-sw2');D=Path(__file__).resolve().parent;repo='/home/icasula/e1-spin-fastpath/src';env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1803/publication-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',repo,*args],input=input,env=env).decode().strip()
parent=git('rev-parse','ae6b82f5');branch='entrega/1803-immutable-fastpath-ready'
assert not git('branch','--list',branch)
git('read-tree',parent)
files=[p for p in D.iterdir() if p.is_file() and p.name!='publication.json']
for p in files:
 obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
c=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1803: certify null immutable target rejection and original fallback; kill missing-guard mutant\n');git('update-ref','refs/heads/'+branch,c);git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==c
binding=[]
for p in files:
 if p.suffix in ['.py','.c','.S']:
  blob=subprocess.check_output(['git','-C',repo,'show',c+':'+str(p.relative_to(R))]);h=hashlib.sha256(p.read_bytes()).hexdigest();assert hashlib.sha256(blob).hexdigest()==h;binding.append(dict(path=str(p.relative_to(R)),sha256=h,blob_sha256=hashlib.sha256(blob).hexdigest()))
(D/'publication.json').write_text(json.dumps(dict(branch=branch,commit=c,remote=remote,parent=parent,source_blob_identity=binding,repository=repo,checkout_status=git('status','--porcelain'),free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2));print(branch,c,remote)
