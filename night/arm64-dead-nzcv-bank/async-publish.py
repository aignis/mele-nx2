from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/arm64-dead-nzcv-bank';repo=Path('/home/icasula/e1-spin-fastpath/src')
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1861-publication-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',str(repo),*args],input=input,env=env).decode().strip()
assert json.loads((O/'async-contract.json').read_text())['task']=='T1861'
parent=git('rev-parse','integration/me1');branch='entrega/1861-nzcv-async-contract'
identity=dict(repository=str(repo),parent=parent,remote_integration=git('ls-remote','origin','refs/heads/integration/me1'),tree_status=git('status','--porcelain'),utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']})
(O/'async-publication-identity.json').write_text(json.dumps(identity,indent=2))
git('read-tree',parent)
for p in list((O/'async-evidence').iterdir())+list(O.glob('async-*')):
 if p.is_file() and p.suffix not in ['.o','.elf','.nro']:
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
commit=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1861: bounded NZCV async observers and diagnostic contract\n')
for b in ['e2/t1861-nzcv-async',branch]:
 git('update-ref','refs/heads/'+b,commit);git('push','origin','refs/heads/'+b+':refs/heads/'+b);remote=git('ls-remote','origin','refs/heads/'+b);assert remote.split()[0]==commit
(O/'async-publication.json').write_text(json.dumps(dict(commit=commit,branch=branch,work_branch='e2/t1861-nzcv-async',remote=remote),indent=2));print(branch,commit,'push verified',remote)
