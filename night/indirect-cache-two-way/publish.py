from pathlib import Path
import subprocess,os,json,datetime,shutil,hashlib,sys
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/indirect-cache-two-way';repo='/home/icasula/e1-spin-fastpath/src'
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1870-publication-index'
def git(*args,data=None):return subprocess.check_output(['git','-C',repo,*args],input=data,env=env).decode().strip()
final='--final' in sys.argv
parent=json.loads((O/'publication.json').read_text())['commit'] if final else '733ec493f0b3ce664cd3fbba680d444a7d9b8888'
branches=['e2/t1870-indirect-two-way','entrega/1870-indirect-two-way']
for b in branches:
 r=git('ls-remote','origin','refs/heads/'+b)
 assert (r.split()[0]==parent if final else not r),'Unexpected remote branch'
git('read-tree',parent)
# Text sources and bounded evidence only; exclude objects, logs and circular publication receipt.
files=[p for p in O.iterdir() if p.suffix in ['.py','.S','.h','.c','.json'] and p.name!='publication.json']
for p in files:
 obj=git('hash-object','-w','--stdin',data=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
commit=git('commit-tree',git('write-tree'),'-p',parent,data=('T1870: '+('seal isolated SoA banks and receipts' if final else 'publish SoA pilot source and compose header')+'\n').encode())
remotes={}
for b in branches:
 git('update-ref','refs/heads/'+b,commit,parent if final else '0'*40)
 git('push','origin','refs/heads/'+b+':refs/heads/'+b)
 remote=git('ls-remote','origin','refs/heads/'+b);assert remote.split()[0]==commit;remotes[b]=remote
receipt={'task':'T1870','commit':commit,'source_commit':json.loads((O/'publication.json').read_text())['commit'] if final else commit,'remotes':remotes,'push_verified':True,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']}}
(O/'publication.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
