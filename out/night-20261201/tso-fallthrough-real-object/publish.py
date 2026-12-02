from pathlib import Path
import subprocess,os,json,hashlib,datetime,shutil
D=Path(__file__).resolve().parent;ROOT=D.parents[2];repo=str(ROOT);parent='da6dc4bc9f892a027f47ff5857095592df63259a';env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/t1885-publication-index';env['GIT_OPTIONAL_LOCKS']='0'
def git(*args,data=None,isolated=True):return subprocess.check_output(['git','-c','safe.directory='+repo,'-C',repo,*args],input=data,env=env if isolated else {k:v for k,v in env.items() if k!='GIT_INDEX_FILE'}).decode().strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
head=git('rev-parse','HEAD',isolated=False);index=sha(ROOT/'.git/index');status=git('status','--porcelain=v1','-uno',isolated=False)
git('read-tree',parent)
files=[p for p in D.iterdir() if p.suffix in ['.py','.json'] and p.name!='publication.json']
for p in files:
 assert p.stat().st_size<100000
 blob=git('hash-object','-w','--stdin',data=p.read_bytes());git('update-index','--add','--cacheinfo','100644',blob,str(p.relative_to(ROOT)))
commit=git('commit-tree',git('write-tree'),'-p',parent,data=b'T1885: retain exact-OFF assembly first cut pending original toolchain\n');rem={}
for b in ['e2/t1885-tso-real-object','entrega/1885-tso-real-object']:
 git('update-ref','refs/heads/'+b,commit,'0'*40);git('push','origin','refs/heads/'+b+':refs/heads/'+b);rem[b]=git('ls-remote','origin','refs/heads/'+b);assert rem[b].split()[0]==commit
assert git('rev-parse','HEAD',isolated=False)==head and sha(ROOT/'.git/index')==index and git('status','--porcelain=v1','-uno',isolated=False)==status
receipt=dict(task='T1885',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commit=commit,parent=parent,push_verified=True,remote=rem,repository=repo,checkout_unchanged=True,real_index_unchanged=True,files={str(p.relative_to(ROOT)):sha(p) for p in files},free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']});(D/'publication.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
