from pathlib import Path
import subprocess,os,json,hashlib,datetime,shutil
D=Path(__file__).resolve().parent;ROOT=D.parents[2];q=D.parent/'tso-fallthrough-entry-fault-contract.json';repo='/home/icasula/e1-spin-fastpath/src';parent='5dd938b0942f119fae6f28673719a2d7cc9e42ad';env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/t1884-publication-index'
def git(*args,data=None):return subprocess.check_output(['git','-C',repo,*args],input=data,env=env).decode().strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
head=git('rev-parse','HEAD');integration=git('rev-parse','integration/me1');status=git('status','--porcelain');git('read-tree',parent)
d=json.loads(q.read_text());d['evidence']={str(p.relative_to(ROOT)):sha(p) for p in D.iterdir() if p.is_file() and p.name!='publication.json'};q.write_text(json.dumps(d,indent=2)+'\n');files=[q,*[p for p in D.iterdir() if p.is_file() and p.name!='publication.json']]
for p in files:
 assert p.stat().st_size<8*1024**2
 blob=git('hash-object','-w','--stdin',data=p.read_bytes());git('update-index','--add','--cacheinfo','100644',blob,str(p.relative_to(ROOT)))
commit=git('commit-tree',git('write-tree'),'-p',parent,data=b'T1884: map cold-start entry and terminal-fault contracts for one TSO site\n');rem={}
for b in ['e2/t1884-tso-entry-fault','entrega/1884-tso-entry-fault']:
 git('update-ref','refs/heads/'+b,commit,'0'*40);git('push','origin','refs/heads/'+b+':refs/heads/'+b);rem[b]=git('ls-remote','origin','refs/heads/'+b);assert rem[b].split()[0]==commit
assert git('rev-parse','HEAD')==head and git('rev-parse','integration/me1')==integration and git('status','--porcelain')==status
receipt=dict(task='T1884',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commit=commit,parent=parent,push_verified=True,remote=rem,repository=repo,checkout_unchanged=True,integration_unchanged=True,files={str(p.relative_to(ROOT)):sha(p) for p in files},free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']});(D/'publication.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(commit=commit,push_verified=True,remote=rem,files=len(files),free_bytes=receipt['free_bytes'])))
